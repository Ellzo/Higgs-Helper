"""
Tests for Embedder Module

Tests for Embedder abstract base class, MockEmbedder, and GeminiEmbedder.
"""

import pytest
import numpy as np
import os

from src.rag.embedder import Embedder, MockEmbedder, GeminiEmbedder, GENAI_AVAILABLE


class TestMockEmbedder:
    """Tests for MockEmbedder class."""
    
    def test_init(self):
        """Test mock embedder initialization."""
        embedder = MockEmbedder(dimension=128)
        assert embedder.embedding_dim == 128
    
    def test_init_default_dimension(self):
        """Test default dimension."""
        embedder = MockEmbedder()
        assert embedder.embedding_dim == 768
    
    def test_embed_text(self):
        """Test embedding a single text."""
        embedder = MockEmbedder(dimension=64)
        
        text = "This is a test sentence"
        embedding = embedder.embed_text(text)
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (64,)
        assert embedding.dtype == np.float32
    
    def test_embed_text_deterministic(self):
        """Test that embeddings are deterministic."""
        embedder1 = MockEmbedder(dimension=64)
        embedder2 = MockEmbedder(dimension=64)
        
        text = "Deterministic test"
        
        emb1 = embedder1.embed_text(text)
        emb2 = embedder2.embed_text(text)
        
        np.testing.assert_array_equal(emb1, emb2)
    
    def test_embed_batch(self):
        """Test embedding multiple texts."""
        embedder = MockEmbedder(dimension=128)
        
        texts = [
            "First text",
            "Second text",
            "Third text"
        ]
        
        embeddings = embedder.embed_batch(texts)
        
        assert isinstance(embeddings, np.ndarray)
        assert embeddings.shape == (3, 128)
        assert embeddings.dtype == np.float32
    
    def test_embed_batch_empty(self):
        """Test embedding empty list."""
        embedder = MockEmbedder(dimension=64)
        
        embeddings = embedder.embed_batch([])
        
        assert embeddings.shape == (0, 64)
    
    def test_embed_batch_single(self):
        """Test embedding single-item list."""
        embedder = MockEmbedder(dimension=32)
        
        embeddings = embedder.embed_batch(["Single text"])
        
        assert embeddings.shape == (1, 32)
    
    def test_different_texts_different_embeddings(self):
        """Test that different texts produce different embeddings."""
        embedder = MockEmbedder(dimension=128)
        
        text1 = "First unique text"
        text2 = "Second unique text"
        
        emb1 = embedder.embed_text(text1)
        emb2 = embedder.embed_text(text2)
        
        # They should be different
        assert not np.allclose(emb1, emb2)
    
    def test_embedding_normalization(self):
        """Test that embeddings are unit normalized."""
        embedder = MockEmbedder(dimension=64)
        
        text = "Test normalization"
        embedding = embedder.embed_text(text)
        
        norm = np.linalg.norm(embedding)
        np.testing.assert_almost_equal(norm, 1.0, decimal=5)
    
    def test_batch_consistency_with_individual(self):
        """Test that batch embedding matches individual embeddings."""
        embedder = MockEmbedder(dimension=128)
        
        texts = ["Text A", "Text B", "Text C"]
        
        # Get batch embeddings
        batch_embs = embedder.embed_batch(texts)
        
        # Get individual embeddings
        individual_embs = [embedder.embed_text(t) for t in texts]
        
        # Compare
        for i, text in enumerate(texts):
            np.testing.assert_array_equal(batch_embs[i], individual_embs[i])
    
    def test_unicode_text(self):
        """Test embedding text with unicode characters."""
        embedder = MockEmbedder(dimension=64)
        
        text = "Higgs boson → γγ decay 中文 العربية"
        embedding = embedder.embed_text(text)
        
        assert embedding.shape == (64,)
        assert not np.any(np.isnan(embedding))


class TestGeminiEmbedder:
    """Tests for GeminiEmbedder class."""
    
    def test_init_requires_genai(self):
        """Test that GeminiEmbedder requires google.generativeai."""
        if not GENAI_AVAILABLE:
            with pytest.raises(ImportError, match="google-generativeai"):
                GeminiEmbedder(api_key="test_key")
    
    @pytest.mark.skipif(not GENAI_AVAILABLE, reason="google-generativeai not installed")
    def test_init_requires_api_key(self):
        """Test that API key is required."""
        # Clear env var
        old_key = os.environ.get("GEMINI_API_KEY")
        if old_key:
            del os.environ["GEMINI_API_KEY"]
        
        try:
            with pytest.raises(ValueError, match="API key"):
                GeminiEmbedder()
        finally:
            if old_key:
                os.environ["GEMINI_API_KEY"] = old_key
    
    @pytest.mark.skipif(not GENAI_AVAILABLE, reason="google-generativeai not installed")
    def test_init_with_api_key_parameter(self):
        """Test initialization with API key parameter."""
        embedder = GeminiEmbedder(api_key="test_key_12345")
        assert embedder.api_key == "test_key_12345"
        assert embedder.embedding_dim == 768
    
    @pytest.mark.skipif(not GENAI_AVAILABLE, reason="google-generativeai not installed")
    def test_init_with_env_api_key(self):
        """Test initialization with API key from environment."""
        old_key = os.environ.get("GEMINI_API_KEY")
        os.environ["GEMINI_API_KEY"] = "env_test_key"
        
        try:
            embedder = GeminiEmbedder()
            assert embedder.api_key == "env_test_key"
        finally:
            if old_key:
                os.environ["GEMINI_API_KEY"] = old_key
            else:
                del os.environ["GEMINI_API_KEY"]
    
    @pytest.mark.skipif(not GENAI_AVAILABLE, reason="google-generativeai not installed")
    def test_init_custom_params(self):
        """Test initialization with custom parameters."""
        embedder = GeminiEmbedder(
            api_key="test_key",
            model="custom-model",
            max_retries=5,
            retry_delay=2.0,
            batch_size=50
        )
        
        assert embedder.model == "custom-model"
        assert embedder.max_retries == 5
        assert embedder.retry_delay == 2.0
        assert embedder.batch_size == 50
    
    @pytest.mark.skipif(not GENAI_AVAILABLE, reason="google-generativeai not installed")
    def test_embedding_dimension(self):
        """Test that embedding dimension is 768."""
        embedder = GeminiEmbedder(api_key="test_key")
        assert embedder.embedding_dim == 768
    
    # Note: The following tests would require a valid API key and make real API calls
    # They are skipped by default but can be run with a valid GEMINI_API_KEY
    
    @pytest.mark.skipif(
        not GENAI_AVAILABLE or not os.getenv("GEMINI_API_KEY"),
        reason="Requires valid GEMINI_API_KEY"
    )
    @pytest.mark.integration
    def test_embed_text_real_api(self):
        """Test embedding with real API (integration test)."""
        embedder = GeminiEmbedder()
        
        text = "The Higgs boson is a fundamental particle in the Standard Model."
        embedding = embedder.embed_text(text)
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (768,)
        assert embedding.dtype == np.float32
        assert not np.any(np.isnan(embedding))
    
    @pytest.mark.skipif(
        not GENAI_AVAILABLE or not os.getenv("GEMINI_API_KEY"),
        reason="Requires valid GEMINI_API_KEY"
    )
    @pytest.mark.integration
    def test_embed_batch_real_api(self):
        """Test batch embedding with real API (integration test)."""
        embedder = GeminiEmbedder(batch_size=2)
        
        texts = [
            "Quarks are elementary particles.",
            "Leptons include electrons and neutrinos.",
            "Bosons are force carrier particles."
        ]
        
        embeddings = embedder.embed_batch(texts)
        
        assert embeddings.shape == (3, 768)
        assert not np.any(np.isnan(embeddings))


class TestEmbedderInterface:
    """Tests for Embedder abstract base class."""
    
    def test_cannot_instantiate_abstract_class(self):
        """Test that Embedder cannot be instantiated directly."""
        with pytest.raises(TypeError):
            Embedder()
    
    def test_subclass_must_implement_methods(self):
        """Test that subclasses must implement abstract methods."""
        
        class IncompleteEmbedder(Embedder):
            pass
        
        with pytest.raises(TypeError):
            IncompleteEmbedder()
    
    def test_valid_subclass(self):
        """Test that a complete subclass can be instantiated."""
        
        class CompleteEmbedder(Embedder):
            def embed_text(self, text: str) -> np.ndarray:
                return np.zeros(64, dtype=np.float32)
            
            def embed_batch(self, texts: list) -> np.ndarray:
                return np.zeros((len(texts), 64), dtype=np.float32)
            
            @property
            def embedding_dim(self) -> int:
                return 64
        
        embedder = CompleteEmbedder()
        assert embedder.embedding_dim == 64
        
        emb = embedder.embed_text("test")
        assert emb.shape == (64,)


class TestEmbedderEdgeCases:
    """Tests for edge cases and error handling."""
    
    def test_empty_string(self):
        """Test embedding empty string."""
        embedder = MockEmbedder(dimension=64)
        
        embedding = embedder.embed_text("")
        
        assert embedding.shape == (64,)
        assert not np.any(np.isnan(embedding))
    
    def test_very_long_text(self):
        """Test embedding very long text."""
        embedder = MockEmbedder(dimension=128)
        
        # Create a long text
        long_text = "The Higgs boson is an elementary particle. " * 1000
        
        embedding = embedder.embed_text(long_text)
        
        assert embedding.shape == (128,)
        assert not np.any(np.isnan(embedding))
    
    def test_special_characters(self):
        """Test text with special characters."""
        embedder = MockEmbedder(dimension=64)
        
        text = "E = mc² • Λ_QCD ≈ 217 MeV • α ≃ 1/137"
        embedding = embedder.embed_text(text)
        
        assert embedding.shape == (64,)
        assert not np.any(np.isnan(embedding))
    
    def test_latex_in_text(self):
        """Test text containing LaTeX."""
        embedder = MockEmbedder(dimension=64)
        
        text = r"The equation $\Delta m^2 = m_t^2 - m_b^2$ describes mass difference"
        embedding = embedder.embed_text(text)
        
        assert embedding.shape == (64,)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
