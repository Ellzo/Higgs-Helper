"""Tests for Streamlit UI

This module contains smoke tests for the Streamlit web interface,
ensuring that the app can be imported and basic functionality works.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Helper class to mock session state with attribute access
class MockSessionState(dict):
    def __getattr__(self, key):
        if key in self:
            return self[key]
        raise AttributeError(f"'MockSessionState' object has no attribute '{key}'")
    
    def __setattr__(self, key, value):
        self[key] = value

def test_streamlit_app_imports():
    """Test that streamlit_app module can be imported."""
    from src.ui import streamlit_app
    assert streamlit_app is not None

def test_load_rag_pipeline_without_api_key():
    """Test RAG pipeline loading fails gracefully without API key."""
    from src.ui.streamlit_app import load_rag_pipeline
    
    with patch('os.getenv', return_value=None):
        # We mock RAGPipeline to raise an error or return None
        with patch('src.ui.streamlit_app.RAGPipeline', side_effect=Exception("No API Key")):
            result = load_rag_pipeline()
            assert result is None

def test_initialize_session_state():
    """Test session state initialization."""
    # Mock the dependencies before importing/re-importing
    with patch.dict(sys.modules, {
        'src.rag.rag_pipeline': MagicMock(),
        'src.physics.calculator': MagicMock()
    }):
        from src.ui import streamlit_app
        import importlib
        importlib.reload(streamlit_app)
        
        # Mock streamlit session_state
        mock_session_state = MockSessionState()
        
        with patch('streamlit.session_state', mock_session_state):
            with patch('src.ui.streamlit_app.load_rag_pipeline', return_value=None):
                # Now PhysicsCalculator should be available to patch if needed, 
                # or we can just rely on the mocked module.
                # But since we reloaded, the class is the mock from sys.modules.
                
                streamlit_app.initialize_session_state()
                
                assert "messages" in mock_session_state
                assert "rag_pipeline" in mock_session_state
                assert "calculator" in mock_session_state
                assert "current_page" in mock_session_state
                assert mock_session_state.messages == []

def test_apply_custom_css():
    """Test custom CSS application."""
    from src.ui.streamlit_app import apply_custom_css
    
    with patch('streamlit.markdown') as mock_markdown:
        apply_custom_css()
        mock_markdown.assert_called_once()
        args = mock_markdown.call_args
        assert 'unsafe_allow_html=True' in str(args)

def test_main_function_structure():
    """Test main function can be called (structure test)."""
    from src.ui.streamlit_app import main
    
    # Mock all streamlit functions
    with patch('streamlit.set_page_config'):
        with patch('streamlit.markdown'):
            with patch('streamlit.sidebar'):
                with patch('src.ui.streamlit_app.initialize_session_state'):
                    with patch('src.ui.streamlit_app.apply_custom_css'):
                        # Main function should be callable
                        assert callable(main)

def test_chat_page_without_pipeline():
    """Test chat page handles missing RAG pipeline."""
    from src.ui.streamlit_app import chat_page
    
    mock_session_state = MockSessionState()
    mock_session_state.rag_pipeline = None
    mock_session_state.messages = []
    
    with patch('streamlit.session_state', mock_session_state):
        with patch('streamlit.header'):
            with patch('streamlit.markdown'):
                with patch('streamlit.spinner'):
                    with patch('streamlit.chat_input', return_value=None):
                        # Mock load_rag_pipeline to return None, triggering the error
                        with patch('src.ui.streamlit_app.load_rag_pipeline', return_value=None):
                            with patch('streamlit.error') as mock_error:
                                chat_page()
                                mock_error.assert_called_once()

def test_code_explainer_page_renders():
    """Test code explainer page renders."""
    from src.ui.streamlit_app import code_explainer_page
    
    with patch('streamlit.header'):
        with patch('streamlit.markdown'):
            with patch('streamlit.selectbox'):
                with patch('streamlit.text_area'):
                    with patch('streamlit.button', return_value=False):
                        code_explainer_page()

def test_physics_calculator_page_renders():
    """Test physics calculator page renders without errors."""
    from src.ui.streamlit_app import physics_calculator_page
    
    mock_calculator = Mock()
    mock_session_state = MockSessionState()
    mock_session_state.calculator = mock_calculator
    
    with patch('streamlit.session_state', mock_session_state):
        with patch('streamlit.header'):
            with patch('streamlit.markdown'):
                with patch('streamlit.selectbox', return_value="Invariant Mass"):
                    with patch('streamlit.subheader'):
                        # Fix: Return 2 columns as expected by the code, using MagicMock for context manager support
                        with patch('streamlit.columns', return_value=[MagicMock(), MagicMock()]):
                            with patch('streamlit.number_input', return_value=0.0):
                                with patch('streamlit.button', return_value=False):
                                    # Should not raise any exceptions
                                    physics_calculator_page()

def test_documents_viewer_page_renders():
    """Test documents viewer page renders."""
    from src.ui.streamlit_app import documents_viewer_page
    
    with patch('streamlit.header'):
        with patch('streamlit.markdown'):
            with patch('streamlit.text_input', return_value=""):
                with patch('streamlit.dataframe'):
                    documents_viewer_page()

def test_config_page_renders():
    """Test configuration page renders without errors."""
    from src.ui.streamlit_app import config_page
    
    with patch('streamlit.header'):
        with patch('streamlit.subheader'):
            with patch('streamlit.selectbox'):
                with patch('streamlit.slider'):
                    with patch('streamlit.button'):
                        config_page()

def test_all_page_functions_exist():
    """Test that all page functions are defined."""
    from src.ui import streamlit_app
    assert hasattr(streamlit_app, 'chat_page')
    assert hasattr(streamlit_app, 'code_explainer_page')
    assert hasattr(streamlit_app, 'physics_calculator_page')
    assert hasattr(streamlit_app, 'documents_viewer_page')
    assert hasattr(streamlit_app, 'config_page')

def test_helper_functions_exist():
    """Test that helper functions are defined."""
    from src.ui import streamlit_app
    assert hasattr(streamlit_app, 'load_config')
    assert hasattr(streamlit_app, 'apply_custom_css')
    assert hasattr(streamlit_app, 'initialize_session_state')
    assert hasattr(streamlit_app, 'load_rag_pipeline')
