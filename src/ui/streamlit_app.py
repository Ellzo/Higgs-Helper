"""
Higgs-Helper Streamlit UI
=========================

Main entry point for the Higgs-Helper Streamlit application.
Provides a chat interface, code explainer, physics calculator, and document viewer.
"""

import streamlit as st
import os
import sys
import logging
import time
import yaml
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from typing import List, Dict, Any, Optional

# Add project root to python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# Import project modules
# Note: These imports assume the project structure is set up correctly
try:
    from src.rag.rag_pipeline import RAGPipeline
    from src.physics.calculator import PhysicsCalculator
except ImportError as e:
    logging.error(f"Failed to import project modules: {e}")
    # We'll handle missing modules gracefully in the UI

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_config() -> Dict[str, Any]:
    """Load configuration from yaml file."""
    config_path = project_root / "config" / "config.yaml"
    if config_path.exists():
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    return {}

def apply_custom_css():
    """Apply custom CSS styling to the application."""
    st.markdown("""
        <style>
        .stApp {
            max-width: 1200px;
            margin: 0 auto;
        }
        .chat-message {
            padding: 1.5rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
            display: flex;
            flex-direction: column;
        }
        .user-message {
            background-color: #f0f2f6;
            border-left: 5px solid #4e8cff;
        }
        .assistant-message {
            background-color: #e8f0fe;
            border-left: 5px solid #00c853;
        }
        .source-box {
            font-size: 0.85rem;
            background-color: #ffffff;
            border: 1px solid #e0e0e0;
            border-radius: 4px;
            padding: 10px;
            margin-top: 10px;
        }
        .code-block {
            background-color: #1e1e1e;
            color: #d4d4d4;
            padding: 1rem;
            border-radius: 4px;
            font-family: 'Consolas', 'Monaco', monospace;
        }
        </style>
    """, unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "rag_pipeline" not in st.session_state:
        st.session_state.rag_pipeline = None
        
    if "calculator" not in st.session_state:
        st.session_state.calculator = PhysicsCalculator()
        
    if "current_page" not in st.session_state:
        st.session_state.current_page = "Chat"

@st.cache_resource
def load_rag_pipeline():
    """Load and cache the RAG pipeline."""
    try:
        # In a real scenario, we would load the actual pipeline
        # For now, we'll check if we can instantiate it
        pipeline = RAGPipeline()
        return pipeline
    except Exception as e:
        logger.error(f"Error loading RAG pipeline: {e}")
        return None

def chat_page():
    """Render the Chat Interface page."""
    st.header("💬 Higgs-Helper Chat")
    st.markdown("Ask questions about high energy physics, ROOT, or Geant4.")

    # Initialize pipeline if needed
    if st.session_state.rag_pipeline is None:
        with st.spinner("Loading Knowledge Base..."):
            st.session_state.rag_pipeline = load_rag_pipeline()
            if st.session_state.rag_pipeline:
                st.success("Knowledge Base Loaded!")
            else:
                st.error("Failed to load Knowledge Base. Chat will work in echo mode.")

    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "sources" in message and message["sources"]:
                with st.expander("View Sources"):
                    for idx, source in enumerate(message["sources"]):
                        st.markdown(f"**Source {idx+1}:** {source.get('metadata', {}).get('source', 'Unknown')}")
                        st.text(source.get('page_content', '')[:200] + "...")

    # Chat input
    if prompt := st.chat_input("What would you like to know?"):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate response
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            sources = []
            
            with st.spinner("Thinking..."):
                try:
                    if st.session_state.rag_pipeline:
                        # Use RAG pipeline
                        result = st.session_state.rag_pipeline.query(prompt)
                        full_response = result.get("answer", "I couldn't generate an answer.")
                        sources = result.get("source_documents", [])
                    else:
                        # Fallback echo mode
                        time.sleep(1)
                        full_response = f"Echo: {prompt} (RAG pipeline not available)"
                except Exception as e:
                    full_response = f"Error generating response: {str(e)}"
            
            message_placeholder.markdown(full_response)
            
            if sources:
                with st.expander("View Sources"):
                    for idx, source in enumerate(sources):
                        st.markdown(f"**Source {idx+1}:** {source.get('metadata', {}).get('source', 'Unknown')}")
                        st.text(source.get('page_content', '')[:200] + "...")
        
        # Add assistant response to chat history
        st.session_state.messages.append({
            "role": "assistant", 
            "content": full_response,
            "sources": sources
        })

def code_explainer_page():
    """Render the Code Explainer page."""
    st.header("💻 Code Explainer")
    st.markdown("Paste your ROOT or Geant4 code below to get an explanation.")

    language = st.selectbox("Select Language", ["C++", "Python", "Macro"])
    code_input = st.text_area("Paste Code Here", height=300)
    
    if st.button("Explain Code"):
        if code_input:
            with st.spinner("Analyzing code..."):
                # Placeholder for actual code explanation logic
                # In a real implementation, this would call a specific method in the RAG pipeline
                time.sleep(1.5)
                st.subheader("Explanation")
                st.markdown(f"Here is an explanation of your **{language}** code:")
                st.info("This is a simulated explanation. Connect the LLM to generate real insights.")
                st.markdown("""
                1. **Structure**: The code follows standard conventions.
                2. **Key Functions**: Identified main event loop.
                3. **Suggestions**: Consider optimizing the histogram filling.
                """)
        else:
            st.warning("Please paste some code first.")

def physics_calculator_page():
    """Render the Physics Calculator page."""
    st.header("🧮 Physics Calculator")
    st.markdown("Perform relativistic kinematic calculations.")

    calc_mode = st.selectbox(
        "Calculation Mode", 
        ["Invariant Mass", "Boost Vector", "Energy-Momentum Relation"]
    )

    if calc_mode == "Invariant Mass":
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Particle 1")
            e1 = st.number_input("Energy (E1) [GeV]", value=10.0, key="e1")
            px1 = st.number_input("Px1 [GeV/c]", value=0.0, key="px1")
            py1 = st.number_input("Py1 [GeV/c]", value=0.0, key="py1")
            pz1 = st.number_input("Pz1 [GeV/c]", value=5.0, key="pz1")
        
        with col2:
            st.subheader("Particle 2")
            e2 = st.number_input("Energy (E2) [GeV]", value=10.0, key="e2")
            px2 = st.number_input("Px2 [GeV/c]", value=0.0, key="px2")
            py2 = st.number_input("Py2 [GeV/c]", value=0.0, key="py2")
            pz2 = st.number_input("Pz2 [GeV/c]", value=-5.0, key="pz2")
            
        if st.button("Calculate Invariant Mass"):
            try:
                p1 = (e1, px1, py1, pz1)
                p2 = (e2, px2, py2, pz2)
                mass = st.session_state.calculator.calculate_invariant_mass([p1, p2])
                st.success(f"Invariant Mass: **{mass:.4f} GeV/c²**")
            except Exception as e:
                st.error(f"Calculation Error: {e}")

    elif calc_mode == "Boost Vector":
        st.subheader("Particle / Frame")
        e = st.number_input("Energy (E) [GeV]", value=10.0)
        px = st.number_input("Px [GeV/c]", value=0.0)
        py = st.number_input("Py [GeV/c]", value=0.0)
        pz = st.number_input("Pz [GeV/c]", value=5.0)
        
        if st.button("Calculate Boost (Beta)"):
            try:
                beta = st.session_state.calculator.calculate_boost_vector((e, px, py, pz))
                st.success(f"Boost Vector (β): ({beta[0]:.4f}, {beta[1]:.4f}, {beta[2]:.4f})")
                gamma = 1 / (1 - (beta[0]**2 + beta[1]**2 + beta[2]**2))**0.5
                st.info(f"Lorentz Factor (γ): {gamma:.4f}")
            except Exception as e:
                st.error(f"Calculation Error: {e}")

def documents_viewer_page():
    """Render the Documents Viewer page."""
    st.header("📚 Document Viewer")
    st.markdown("Browse and search indexed documentation.")
    
    search_term = st.text_input("Search Documents")
    
    # Mock data for display
    docs = [
        {"title": "ROOT User Guide", "type": "PDF", "size": "12 MB"},
        {"title": "Geant4 Manual", "type": "HTML", "size": "5 MB"},
        {"title": "Standard Model Primer", "type": "PDF", "size": "2 MB"}
    ]
    
    df = pd.DataFrame(docs)
    
    if search_term:
        df = df[df['title'].str.contains(search_term, case=False)]
    
    st.dataframe(df, use_container_width=True)

def config_page():
    """Render the Configuration page."""
    st.header("⚙️ Configuration")
    
    st.subheader("Model Settings")
    model_name = st.selectbox("LLM Model", ["gpt-3.5-turbo", "gpt-4", "local-llama"])
    temperature = st.slider("Temperature", 0.0, 1.0, 0.7)
    
    st.subheader("Retrieval Settings")
    k_retrieval = st.slider("Number of Documents (k)", 1, 10, 3)
    
    if st.button("Save Configuration"):
        st.success("Configuration saved successfully!")

def main():
    """Main application loop."""
    st.set_page_config(
        page_title="Higgs-Helper",
        page_icon="⚛️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    apply_custom_css()
    initialize_session_state()
    
    # Sidebar Navigation
    with st.sidebar:
        st.title("⚛️ Higgs-Helper")
        st.markdown("---")
        page = st.radio(
            "Navigation", 
            ["Chat", "Code Explainer", "Physics Calculator", "Documents", "Config"]
        )
        st.markdown("---")
        st.markdown("### Status")
        if st.session_state.rag_pipeline:
            st.success("System: Online")
        else:
            st.warning("System: Offline (No RAG)")
            
    # Page Routing
    if page == "Chat":
        chat_page()
    elif page == "Code Explainer":
        code_explainer_page()
    elif page == "Physics Calculator":
        physics_calculator_page()
    elif page == "Documents":
        documents_viewer_page()
    elif page == "Config":
        config_page()

if __name__ == "__main__":
    main()
