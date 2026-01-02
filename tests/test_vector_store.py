"""
Tests for Vector Store Module

Tests for FAISSVectorStore and MetadataStore classes.
"""

import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path

from src.rag.vector_store import FAISSVectorStore, MetadataStore


class TestMetadataStore:
    """Tests for MetadataStore class."""
    
    def test_init(self):
        """Test metadata store initialization."""
        store = MetadataStore()
        assert store.metadata == {}
    
    def test_add_and_get(self):
        """Test adding and retrieving metadata."""
        store = MetadataStore()
        
        metadata = {"text": "test", "source": "doc1"}
        store.add("id1", metadata)
        
        retrieved = store.get("id1")
        assert retrieved == metadata
    
    def test_get_nonexistent(self):
        """Test retrieving non-existent metadata."""
        store = MetadataStore()
        assert store.get("nonexistent") is None
    
    def test_get_batch(self):
        """Test batch retrieval of metadata."""
        store = MetadataStore()
        
        store.add("id1", {"value": 1})
        store.add("id2", {"value": 2})
        store.add("id3", {"value": 3})
        
        results = store.get_batch(["id1", "id3", "nonexistent", "id2"])
        
        assert len(results) == 4
        assert results[0] == {"value": 1}
        assert results[1] == {"value": 3}
        assert results[2] is None
        assert results[3] == {"value": 2}
    
    def test_save_and_load(self):
        """Test saving and loading metadata to/from file."""
        store = MetadataStore()
        
        store.add("id1", {"text": "chunk 1", "source": "doc1"})
        store.add("id2", {"text": "chunk 2", "source": "doc2"})
        store.add("id3", {"text": "chunk 3", "source": "doc1"})
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
            temp_path = f.name
        
        try:
            store.save(temp_path)
            
            # Load into new store
            new_store = MetadataStore()
            new_store.load(temp_path)
            
            assert len(new_store.metadata) == 3
            assert new_store.get("id1") == {"text": "chunk 1", "source": "doc1"}
            assert new_store.get("id2") == {"text": "chunk 2", "source": "doc2"}
            assert new_store.get("id3") == {"text": "chunk 3", "source": "doc1"}
        finally:
            Path(temp_path).unlink()
    
    def test_overwrite_metadata(self):
        """Test overwriting existing metadata."""
        store = MetadataStore()
        
        store.add("id1", {"value": 1})
        assert store.get("id1") == {"value": 1}
        
        store.add("id1", {"value": 2})
        assert store.get("id1") == {"value": 2}


class TestFAISSVectorStore:
    """Tests for FAISSVectorStore class."""
    
    def test_init(self):
        """Test vector store initialization."""
        store = FAISSVectorStore(dimension=128)
        
        assert store.dimension == 128
        assert store.index_type == "Flat"
        assert store.index is not None
        assert store.index.ntotal == 0
    
    def test_init_with_index_type(self):
        """Test initialization with different index types."""
        store_l2 = FAISSVectorStore(dimension=64, index_type="Flat")
        assert store_l2.index_type == "Flat"
        
        store_ip = FAISSVectorStore(dimension=64, index_type="FlatIP")
        assert store_ip.index_type == "FlatIP"
    
    def test_init_invalid_index_type(self):
        """Test initialization with invalid index type."""
        with pytest.raises(ValueError, match="Unsupported index type"):
            FAISSVectorStore(dimension=64, index_type="InvalidType")
    
    def test_add_vectors(self):
        """Test adding vectors to the store."""
        store = FAISSVectorStore(dimension=128)
        
        ids = ["id1", "id2", "id3"]
        vectors = np.random.randn(3, 128).astype(np.float32)
        metadata = [
            {"text": "chunk 1"},
            {"text": "chunk 2"},
            {"text": "chunk 3"}
        ]
        
        store.add_vectors(ids, vectors, metadata)
        
        assert store.index.ntotal == 3
        assert len(store.id_to_index) == 3
        assert len(store.index_to_id) == 3
        assert store.next_index == 3
    
    def test_add_vectors_mismatched_lengths(self):
        """Test error when ids, vectors, and metadata have different lengths."""
        store = FAISSVectorStore(dimension=64)
        
        ids = ["id1", "id2"]
        vectors = np.random.randn(3, 64)
        metadata = [{"text": "1"}, {"text": "2"}]
        
        with pytest.raises(ValueError, match="must have the same length"):
            store.add_vectors(ids, vectors, metadata)
    
    def test_add_vectors_wrong_dimension(self):
        """Test error when vector dimension doesn't match."""
        store = FAISSVectorStore(dimension=128)
        
        ids = ["id1"]
        vectors = np.random.randn(1, 64)  # Wrong dimension
        metadata = [{"text": "1"}]
        
        with pytest.raises(ValueError, match="does not match"):
            store.add_vectors(ids, vectors, metadata)
    
    def test_search(self):
        """Test searching for nearest neighbors."""
        store = FAISSVectorStore(dimension=64)
        
        # Create some vectors
        vectors = np.random.randn(10, 64).astype(np.float32)
        ids = [f"id{i}" for i in range(10)]
        metadata = [{"index": i} for i in range(10)]
        
        store.add_vectors(ids, vectors, metadata)
        
        # Search with first vector (should return itself as closest)
        query = vectors[0]
        results = store.search(query, k=3)
        
        assert len(results) == 3
        assert results[0][0] == "id0"  # First result is the query itself
        assert results[0][1] < 0.01  # Distance should be near zero
        assert results[0][2] == {"index": 0}
    
    def test_search_empty_index(self):
        """Test searching on empty index."""
        store = FAISSVectorStore(dimension=64)
        
        query = np.random.randn(64)
        results = store.search(query, k=5)
        
        assert results == []
    
    def test_search_k_larger_than_index(self):
        """Test search with k larger than number of vectors."""
        store = FAISSVectorStore(dimension=64)
        
        vectors = np.random.randn(3, 64).astype(np.float32)
        ids = ["id1", "id2", "id3"]
        metadata = [{"i": i} for i in range(3)]
        
        store.add_vectors(ids, vectors, metadata)
        
        query = vectors[0]
        results = store.search(query, k=10)
        
        # Should return only 3 results
        assert len(results) == 3
    
    def test_search_with_1d_query(self):
        """Test search with 1D query vector."""
        store = FAISSVectorStore(dimension=64)
        
        vectors = np.random.randn(5, 64).astype(np.float32)
        ids = [f"id{i}" for i in range(5)]
        metadata = [{"i": i} for i in range(5)]
        
        store.add_vectors(ids, vectors, metadata)
        
        # Use 1D query
        query = vectors[0].flatten()
        assert query.ndim == 1
        
        results = store.search(query, k=2)
        assert len(results) == 2
    
    def test_save_and_load(self):
        """Test saving and loading vector store."""
        store = FAISSVectorStore(dimension=128)
        
        # Add some vectors
        vectors = np.random.randn(5, 128).astype(np.float32)
        ids = [f"id{i}" for i in range(5)]
        metadata = [{"text": f"chunk {i}"} for i in range(5)]
        
        store.add_vectors(ids, vectors, metadata)
        
        # Save to temporary directory
        temp_dir = tempfile.mkdtemp()
        
        try:
            store.save(temp_dir)
            
            # Check files exist
            assert (Path(temp_dir) / "faiss.index").exists()
            assert (Path(temp_dir) / "metadata.jsonl").exists()
            assert (Path(temp_dir) / "mappings.json").exists()
            
            # Load into new store
            new_store = FAISSVectorStore(dimension=128)
            new_store.load(temp_dir)
            
            assert new_store.index.ntotal == 5
            assert new_store.dimension == 128
            assert new_store.index_type == "Flat"
            assert len(new_store.id_to_index) == 5
            assert len(new_store.index_to_id) == 5
            assert new_store.next_index == 5
            
            # Test search works on loaded store
            query = vectors[0]
            results = new_store.search(query, k=2)
            assert len(results) == 2
            assert results[0][0] == "id0"
            
        finally:
            shutil.rmtree(temp_dir)
    
    def test_incremental_addition(self):
        """Test adding vectors incrementally."""
        store = FAISSVectorStore(dimension=64)
        
        # Add first batch
        vectors1 = np.random.randn(3, 64).astype(np.float32)
        ids1 = ["id1", "id2", "id3"]
        metadata1 = [{"batch": 1, "i": i} for i in range(3)]
        
        store.add_vectors(ids1, vectors1, metadata1)
        assert store.index.ntotal == 3
        
        # Add second batch
        vectors2 = np.random.randn(2, 64).astype(np.float32)
        ids2 = ["id4", "id5"]
        metadata2 = [{"batch": 2, "i": i} for i in range(2)]
        
        store.add_vectors(ids2, vectors2, metadata2)
        assert store.index.ntotal == 5
        
        # Search should work across all vectors
        query = vectors1[0]
        results = store.search(query, k=5)
        assert len(results) == 5
    
    def test_metadata_synchronization(self):
        """Test that metadata stays synchronized with vector indices."""
        store = FAISSVectorStore(dimension=32)
        
        vectors = np.random.randn(10, 32).astype(np.float32)
        ids = [f"id{i}" for i in range(10)]
        metadata = [{"value": i * 10} for i in range(10)]
        
        store.add_vectors(ids, vectors, metadata)
        
        # Search and verify metadata
        query = vectors[5]
        results = store.search(query, k=3)
        
        # First result should be the query vector itself
        assert results[0][0] == "id5"
        assert results[0][2]["value"] == 50
    
    def test_persistence_with_different_index_types(self):
        """Test save/load with FlatIP index type."""
        store = FAISSVectorStore(dimension=64, index_type="FlatIP")
        
        vectors = np.random.randn(3, 64).astype(np.float32)
        ids = ["id1", "id2", "id3"]
        metadata = [{"i": i} for i in range(3)]
        
        store.add_vectors(ids, vectors, metadata)
        
        temp_dir = tempfile.mkdtemp()
        
        try:
            store.save(temp_dir)
            
            new_store = FAISSVectorStore(dimension=64)
            new_store.load(temp_dir)
            
            assert new_store.index_type == "FlatIP"
            assert new_store.index.ntotal == 3
        finally:
            shutil.rmtree(temp_dir)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
