"""
Tests for Retriever Module

Tests for Retriever and PhysicsReranker classes.
"""

import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path

from src.rag.retriever import Retriever, PhysicsReranker, RetrievedChunk
from src.rag.vector_store import FAISSVectorStore, MetadataStore
from src.rag.embedder import MockEmbedder


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store with test data."""
    store = FAISSVectorStore(dimension=64)
    
    # Create test vectors
    np.random.seed(42)
    vectors = np.random.randn(10, 64).astype(np.float32)
    
    ids = [f"chunk_{i}" for i in range(10)]
    metadata = [
        {"text": f"Text {i}", "has_latex": i % 2 == 0, "has_code": i % 3 == 0,
         "detector_mentions": ["ATLAS"] if i % 4 == 0 else [],
         "chunk_type": "theory", "source": f"doc_{i % 3}.md"}
        for i in range(10)
    ]
    
    store.add_vectors(ids, vectors, metadata)
    return store


@pytest.fixture
def mock_embedder():
    """Create a mock embedder."""
    return MockEmbedder(dimension=64)


@pytest.fixture
def retriever(mock_vector_store, mock_embedder):
    """Create a retriever with mock components."""
    return Retriever(mock_vector_store, mock_embedder, k=5)


class TestRetrievedChunk:
    """Tests for RetrievedChunk dataclass."""
    
    def test_create_chunk(self):
        """Test creating a retrieved chunk."""
        chunk = RetrievedChunk(
            id="test_id",
            text="test text",
            metadata={"source": "test.md"},
            score=0.95
        )
        
        assert chunk.id == "test_id"
        assert chunk.text == "test text"
        assert chunk.score == 0.95
        assert chunk.rerank_score is None
    
    def test_chunk_with_rerank_score(self):
        """Test chunk with rerank score."""
        chunk = RetrievedChunk(
            id="test_id",
            text="test text",
            metadata={},
            score=0.80,
            rerank_score=0.95
        )
        
        assert chunk.rerank_score == 0.95


class TestRetriever:
    """Tests for Retriever class."""
    
    def test_initialization(self, mock_vector_store, mock_embedder):
        """Test retriever initialization."""
        retriever = Retriever(mock_vector_store, mock_embedder, k=10)
        
        assert retriever.vector_store == mock_vector_store
        assert retriever.embedder == mock_embedder
        assert retriever.k == 10
    
    def test_retrieve_basic(self, retriever):
        """Test basic retrieval."""
        query = "test query about physics"
        chunks = retriever.retrieve(query)
        
        assert len(chunks) == 5  # k=5
        assert all(isinstance(c, RetrievedChunk) for c in chunks)
        assert all(hasattr(c, 'score') for c in chunks)
    
    def test_retrieve_empty_query(self, retriever):
        """Test retrieval with empty query."""
        chunks = retriever.retrieve("")
        
        assert chunks == []
    
    def test_retrieve_whitespace_query(self, retriever):
        """Test retrieval with whitespace-only query."""
        chunks = retriever.retrieve("   ")
        
        assert chunks == []
    
    def test_retrieve_custom_k(self, retriever):
        """Test retrieval with custom k value."""
        query = "test query"
        chunks = retriever.retrieve(query, k=3)
        
        assert len(chunks) == 3
    
    def test_retrieve_k_larger_than_index(self, retriever):
        """Test retrieval with k larger than index size."""
        query = "test query"
        chunks = retriever.retrieve(query, k=100)
        
        # Should return all available chunks (10)
        assert len(chunks) == 10
    
    def test_retrieve_scores_positive(self, retriever):
        """Test that scores are positive."""
        query = "test query"
        chunks = retriever.retrieve(query)
        
        for chunk in chunks:
            assert chunk.score > 0
    
    def test_retrieve_chunks_have_metadata(self, retriever):
        """Test that retrieved chunks include metadata."""
        query = "test query"
        chunks = retriever.retrieve(query)
        
        for chunk in chunks:
            assert "text" in chunk.metadata
            assert "source" in chunk.metadata
    
    def test_embed_query(self, retriever):
        """Test query embedding."""
        query = "test physics query"
        embedding = retriever._embed_query(query)
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (64,)
    
    def test_fetch_chunks(self, retriever):
        """Test fetching chunks by IDs."""
        ids = ["chunk_0", "chunk_2", "chunk_5"]
        chunks = retriever._fetch_chunks(ids)
        
        assert len(chunks) == 3
        assert all(c.id in ids for c in chunks)
    
    def test_fetch_chunks_nonexistent(self, retriever):
        """Test fetching non-existent chunks."""
        ids = ["nonexistent_1", "nonexistent_2"]
        chunks = retriever._fetch_chunks(ids)
        
        # Should return empty list (metadata not found)
        assert len(chunks) == 0


class TestPhysicsReranker:
    """Tests for PhysicsReranker class."""
    
    def test_initialization(self):
        """Test reranker initialization."""
        reranker = PhysicsReranker(
            latex_boost=1.5,
            code_boost=1.3,
            detector_boost=1.2
        )
        
        assert reranker.latex_boost == 1.5
        assert reranker.code_boost == 1.3
        assert reranker.detector_boost == 1.2
    
    def test_initialization_defaults(self):
        """Test default boost values."""
        reranker = PhysicsReranker()
        
        assert reranker.latex_boost == 1.2
        assert reranker.code_boost == 1.15
        assert reranker.detector_boost == 1.1
    
    def test_rerank_empty_list(self):
        """Test re-ranking empty list."""
        reranker = PhysicsReranker()
        chunks = reranker.rerank("test query", [])
        
        assert chunks == []
    
    def test_rerank_adds_rerank_score(self):
        """Test that re-ranking adds rerank_score to chunks."""
        reranker = PhysicsReranker()
        
        chunks = [
            RetrievedChunk("id1", "text", {"has_latex": False}, 0.8),
            RetrievedChunk("id2", "text", {"has_latex": False}, 0.7)
        ]
        
        reranked = reranker.rerank("query", chunks)
        
        for chunk in reranked:
            assert chunk.rerank_score is not None
    
    def test_rerank_latex_boost(self):
        """Test LaTeX content boost."""
        reranker = PhysicsReranker(latex_boost=2.0)
        
        chunk_with_latex = RetrievedChunk(
            "id1", "text", {"has_latex": True}, 0.5
        )
        chunk_without_latex = RetrievedChunk(
            "id2", "text", {"has_latex": False}, 0.5
        )
        
        chunks = [chunk_without_latex, chunk_with_latex]
        query = "What is the equation for mass?"
        
        reranked = reranker.rerank(query, chunks)
        
        # Chunk with LaTeX should be boosted
        assert reranked[0].id == "id1"  # LaTeX chunk ranked first
        assert reranked[0].rerank_score > reranked[1].rerank_score
    
    def test_rerank_code_boost(self):
        """Test code content boost."""
        reranker = PhysicsReranker(code_boost=2.0)
        
        chunk_with_code = RetrievedChunk(
            "id1", "text", {"has_code": True}, 0.5
        )
        chunk_without_code = RetrievedChunk(
            "id2", "text", {"has_code": False}, 0.5
        )
        
        chunks = [chunk_without_code, chunk_with_code]
        query = "Show me ROOT code example"
        
        reranked = reranker.rerank(query, chunks)
        
        # Chunk with code should be boosted
        assert reranked[0].id == "id1"
        assert reranked[0].rerank_score > reranked[1].rerank_score
    
    def test_rerank_detector_boost(self):
        """Test detector mention boost."""
        reranker = PhysicsReranker(detector_boost=2.0)
        
        chunk_with_detector = RetrievedChunk(
            "id1", "text", {"detector_mentions": ["ATLAS"]}, 0.5
        )
        chunk_without_detector = RetrievedChunk(
            "id2", "text", {"detector_mentions": []}, 0.5
        )
        
        chunks = [chunk_without_detector, chunk_with_detector]
        query = "Tell me about ATLAS detector"
        
        reranked = reranker.rerank(query, chunks)
        
        # Chunk with detector mention should be boosted
        assert reranked[0].id == "id1"
        assert reranked[0].rerank_score > reranked[1].rerank_score
    
    def test_rerank_multiple_boosts(self):
        """Test multiple boosts applied together."""
        reranker = PhysicsReranker(latex_boost=1.5, code_boost=1.5)
        
        chunk_both = RetrievedChunk(
            "id1", "text", {"has_latex": True, "has_code": True}, 0.5
        )
        chunk_one = RetrievedChunk(
            "id2", "text", {"has_latex": True, "has_code": False}, 0.5
        )
        chunk_none = RetrievedChunk(
            "id3", "text", {"has_latex": False, "has_code": False}, 0.5
        )
        
        chunks = [chunk_none, chunk_one, chunk_both]
        query = "Calculate using code and equations"
        
        reranked = reranker.rerank(query, chunks)
        
        # Chunk with both should be ranked first
        assert reranked[0].id == "id1"
        # Multiplicative boost: 0.5 * 1.5 * 1.5 = 1.125
        assert reranked[0].rerank_score == 0.5 * 1.5 * 1.5
    
    def test_needs_math_detection(self):
        """Test math query detection."""
        reranker = PhysicsReranker()
        
        assert reranker._needs_math("calculate the mass")
        assert reranker._needs_math("what is the equation")
        assert reranker._needs_math("show me the formula")
        assert not reranker._needs_math("tell me about higgs")
    
    def test_needs_code_detection(self):
        """Test code query detection."""
        reranker = PhysicsReranker()
        
        assert reranker._needs_code("show me root code")
        assert reranker._needs_code("python example")
        assert reranker._needs_code("how to implement")
        assert not reranker._needs_code("what is mass")
    
    def test_mentions_detector_detection(self):
        """Test detector mention detection."""
        reranker = PhysicsReranker()
        
        assert reranker._mentions_detector("atlas detector")
        assert reranker._mentions_detector("cms experiment")
        assert reranker._mentions_detector("lhcb results")
        assert not reranker._mentions_detector("standard model")
    
    def test_calculate_final_score_no_boosts(self):
        """Test score calculation with no boosts."""
        reranker = PhysicsReranker()
        chunk = RetrievedChunk("id", "text", {}, 0.8)
        
        score = reranker._calculate_final_score(chunk, [])
        assert score == 0.8
    
    def test_calculate_final_score_with_boosts(self):
        """Test score calculation with boosts."""
        reranker = PhysicsReranker()
        chunk = RetrievedChunk("id", "text", {}, 0.5)
        
        score = reranker._calculate_final_score(chunk, [2.0, 1.5])
        assert score == 0.5 * 2.0 * 1.5  # 1.5


class TestRetrieverIntegration:
    """Integration tests for retriever with reranker."""
    
    def test_retriever_with_reranker(self, mock_vector_store, mock_embedder):
        """Test retriever with reranker integration."""
        retriever = Retriever(mock_vector_store, mock_embedder, k=5)
        reranker = PhysicsReranker()
        
        # Retrieve and rerank
        query = "Calculate mass using equations"
        chunks = retriever.retrieve(query)
        reranked = reranker.rerank(query, chunks)
        
        assert len(reranked) == 5
        assert all(c.rerank_score is not None for c in reranked)
        
        # Check that chunks are sorted by rerank score
        scores = [c.rerank_score for c in reranked]
        assert scores == sorted(scores, reverse=True)
    
    def test_end_to_end_retrieval(self):
        """Test complete retrieval workflow."""
        # Create fresh components
        store = FAISSVectorStore(dimension=128)
        embedder = MockEmbedder(dimension=128)
        
        # Add some test data
        texts = [
            "The Higgs boson has a mass of 125 GeV",
            "ROOT is a C++ framework for data analysis",
            "The ATLAS detector is located at CERN",
            "Python uproot library reads ROOT files"
        ]
        
        vectors = np.array([embedder.embed_text(t) for t in texts])
        ids = [f"doc_{i}" for i in range(len(texts))]
        metadata = [
            {"text": text, "has_latex": True, "has_code": False, "detector_mentions": [], "source": "test.md"}
            for text in texts
        ]
        
        store.add_vectors(ids, vectors, metadata)
        
        # Create retriever
        retriever = Retriever(store, embedder, k=2)
        reranker = PhysicsReranker()
        
        # Query
        query = "Tell me about the Higgs mass"
        chunks = retriever.retrieve(query)
        reranked = reranker.rerank(query, chunks)
        
        assert len(reranked) == 2
        # Just verify we got results - mock embedder gives deterministic but not semantic results
        assert all(c.text in texts for c in reranked)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
