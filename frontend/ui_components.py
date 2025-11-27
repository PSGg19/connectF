# rag_agent_app/frontend/ui_components.py

import streamlit as st
from backend_api import upload_document_to_backend

def display_header():
    """Renders the main title and introductory markdown in the main page."""
    st.markdown(
        """
        <style>
            .main-header {
                font-size: 3rem;
                font-weight: 700;
                color: #2E86C1;
                text-align: center;
                padding-bottom: 20px;
            }
            .sub-header {
                text-align: center;
                color: #5D6D7E;
                padding-bottom: 30px;
            }
        </style>
        """, 
        unsafe_allow_html=True
    )
    st.markdown('<p class="main-header">🤖 Smart AI Agent</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">I can answer questions using internal knowledge or by searching the web. Check the sidebar for settings!</p>', unsafe_allow_html=True)

def render_sidebar(fastapi_base_url: str):
    """
    Renders the sidebar with document upload and agent settings.
    """
    with st.sidebar:
        st.header("⚙️ Controls & Settings")
        st.markdown("---")

        # --- Document Upload Section ---
        st.subheader("🧠 Knowledge Base")
        with st.expander("Upload a PDF Document", expanded=False):
            uploaded_file = st.file_uploader(
                "Upload a PDF to the agent's knowledge base.", 
                type="pdf", 
                key="pdf_uploader"
            )
            
            if st.button("Upload & Process PDF", key="upload_pdf_button", use_container_width=True):
                if uploaded_file is not None:
                    with st.spinner(f"Processing {uploaded_file.name}..."):
                        try:
                            upload_data = upload_document_to_backend(fastapi_base_url, uploaded_file)
                            st.success(f"✅ Successfully indexed '{upload_data.get('filename')}'!")
                            st.info(f"📄 Processed {upload_data.get('processed_chunks')} text chunks.")
                        except Exception as e:
                            st.error(f"❌ Error during upload: {e}")
                else:
                    st.warning("⚠️ Please select a PDF file first.")
        
        st.markdown("---")

        # --- Agent Settings Section ---
        st.subheader("🤖 Agent Behavior")
        st.session_state.web_search_enabled = st.toggle(
            "Enable Web Search", 
            value=st.session_state.get("web_search_enabled", True),
            help="If enabled, the agent can use a web search tool. If disabled, it relies solely on its internal knowledge base."
        )
        st.info(f"Web search is currently **{'ENABLED' if st.session_state.web_search_enabled else 'DISABLED'}**.")
        
        st.markdown("---")
        st.markdown("Made with ❤️ by SN Supratim")


def display_chat_history():
    """Displays all messages currently in the session state chat history."""
    for message in st.session_state.get("messages", []):
        avatar = "👤" if message["role"] == "user" else "🤖"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

def display_trace_events(trace_events: list):
    """
    Renders the detailed agent workflow trace in a styled, expandable section.
    """
    if not trace_events:
        return

    st.markdown("---")
    with st.expander("🔬 **Agent Workflow Trace**", expanded=False):
        if not trace_events:
            st.info("No trace events to display for the last message.")
            return

        # Define icons for different nodes
        icon_map = {
            'router': "🔀",
            'rag_lookup': "📚",
            'web_search': "🌐",
            'answer': "💡",
            '__end__': "🏁"
        }

        for i, event in enumerate(trace_events):
            node_name = event.get('node_name', 'Unknown')
            icon = icon_map.get(node_name, "⚙️")
            
            st.markdown(f"#### {icon} Step {i + 1}: **{node_name.replace('_', ' ').title()}**")
            
            # --- Description ---
            if 'description' in event:
                st.markdown(f"> _{event['description']}_")
            
            # --- Details ---
            details = event.get('details', {})
            if not details:
                st.markdown("---")
                continue

            # --- RAG Lookup Details ---
            if node_name == 'rag_lookup' and 'sufficiency_verdict' in details:
                verdict = details['sufficiency_verdict']
                if verdict == "Sufficient":
                    st.success(f"**✅ RAG Verdict:** {verdict} - Found relevant information in the knowledge base.")
                else:
                    st.warning(f"**⚠️ RAG Verdict:** {verdict} - Information not sufficient. Expanding search.")
                
                if 'retrieved_content_summary' in details:
                    with st.popover("View Content Summary"):
                        st.markdown(f"**Retrieved:** `{details['retrieved_content_summary']}`")

            # --- Web Search Details ---
            elif node_name == 'web_search' and 'retrieved_content_summary' in details:
                st.info("**🌐 Web Search initiated.**")
                with st.popover("View Search Results Summary"):
                    st.markdown(f"**Found:** `{details['retrieved_content_summary']}`")

            # --- Router Details ---
            elif node_name == 'router' and 'router_override_reason' in details:
                st.info(f"**🚦 Router Override:** {details['router_override_reason']}")
                st.json({
                    "Initial Decision": details.get('initial_decision', 'N/A'),
                    "Final Decision": details.get('final_decision', 'N/A')
                })

            # --- Generic Details as JSON ---
            else:
                with st.popover("View Raw Details"):
                    st.json(details)
            
            st.markdown("---")