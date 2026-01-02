"""
Vector Store Module

This module provides vector storage and similarity search capabilities
using FAISS, with optional ChromaDB support.
"""

from typing import List, Dict, Any, Optional
import numpy as np
import json
import os
from pathlib import Path
import logging

# Optional FAISS import
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logging.warning("FAISS not available. Install with: pip install faiss-cpu")

logger = logging.getLogger(__name__)


class MetadataStore:
    """
    Storage for chunk metadata alongside vector indices.
    
    Maintains a mapping between vector IDs and their associated metadata,
    stored in JSONL format for easy inspection and modification.
    """
    
    def __init__(self):
        """Initialize empty metadata store."""
        self.metadata: Dict[str, Dict[str, Any]] = {}
    
    def add(self, id: str, metadata: Dict[str, Any]) -> None:
        """
        Add metadata for an ID.
        
        Args:
            id: Unique identifier
            metadata: Metadata dictionary
        """
        self.metadata[id] = metadata
        logger.debug(f"Added metadata for ID: {id}")
    
    def get(self, id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve metadata for an ID.
        
        Args:
            id: Unique identifier
            
        Returns:
            Metadata dictionary or None if not found
        """
        return self.metadata.get(id)
    
    def get_batch(self, ids: List[str]) -> List[Optional[Dict[str, Any]]]:
        """
        Retrieve metadata for multiple IDs.
        
        Args:
            ids: List of unique identifiers
            
        Returns:
            List of metadata dictionaries
        """
        return [self.metadata.get(id) for id in ids]
    
    def save(self, path: str) -> None:
        """Save metadata to JSONL file."""
        path_obj = Path(path)
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            for id, metadata in self.metadata.items():
                record = {"id": id, "metadata": metadata}
                f.write(json.dumps(record, ensure_ascii=False) + '\n')
        
        logger.info(f"Saved {len(self.metadata)} metadata records to {path}")
    
    def load(self, path: str) -> None:
        """Load metadata from JSONL file."""
        self.metadata.clear()
        
        with open(path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    record = json.loads(line)
                    self.metadata[record['id']] = record['metadata']
                except (json.JSONDecodeError, KeyError) as e:
                    logger.warning(f"Skipping invalid record at line {line_num}: {e}")
        
        logger.info(f"Loaded {len(self.metadata)} metadata records from {path}")


class FAISSVectorStore:
    """
    FAISS-based vector store for similarity search.
    
    Provides efficient vector storage and nearest neighbor search
    using Facebook's FAISS library.
    """
    
    def __init__(
        self,
        dimension: int,
        index_type: str = "Flat"
    ):
        """
        Initialize FAISS vector store.
        
        Args:
            dimension: Embedding dimension
            index_type: FAISS index type ('Flat', 'IVF', etc.)
        """
        if not FAISS_AVAILABLE:
            raise ImportError(
                "FAISS is not installed. Install with: pip install faiss-cpu"
            )
        
        self.dimension = dimension
        self.index_type = index_type
        self.metadata_store = MetadataStore()
        self.id_to_index: Dict[str, int] = {}  # Map IDs to FAISS indices
        self.index_to_id: Dict[int, str] = {}  # Map FAISS indices to IDs
        self.next_index = 0
        
        # Create FAISS index based on type
        if index_type == "Flat":
            # L2 distance (Euclidean)
            self.index = faiss.IndexFlatL2(dimension)
        elif index_type == "FlatIP":
            # Inner product (for normalized vectors, equivalent to cosine similarity)
            self.index = faiss.IndexFlatIP(dimension)
        else:
            raise ValueError(f"Unsupported index type: {index_type}")
        
        logger.info(f"Initialized FAISS vector store: dimension={dimension}, type={index_type}")
    
    def add_vectors(
        self,
        ids: List[str],
        vectors: np.ndarray,
        metadata: List[Dict[str, Any]]
    ) -> None:
        """
        Add vectors with metadata to the store.
        
        Args:
            ids: Unique identifiers for vectors
            vectors: Vector embeddings (n_vectors, dimension)
            metadata: Metadata for each vector
        """
        if len(ids) != len(vectors) or len(ids) != len(metadata):
            raise ValueError("ids, vectors, and metadata must have the same length")
        
        if vectors.shape[1] != self.dimension:
            raise ValueError(
                f"Vector dimension {vectors.shape[1]} does not match "
                f"index dimension {self.dimension}"
            )
        
        # Convert to float32 for FAISS
        vectors = vectors.astype(np.float32)
        
        # Add vectors to FAISS index
        self.index.add(vectors)
        
        # Update mappings and metadata
        for i, (id, meta) in enumerate(zip(ids, metadata)):
            faiss_idx = self.next_index + i
            self.id_to_index[id] = faiss_idx
            self.index_to_id[faiss_idx] = id
            self.metadata_store.add(id, meta)
        
        self.next_index += len(ids)
        logger.info(f"Added {len(ids)} vectors to index (total: {self.index.ntotal})")
    
    def search(
        self,
        query_vector: np.ndarray,
        k: int = 10
    ) -> List[tuple]:
        """
        Search for k nearest neighbors.
        
        Args:
            query_vector: Query embedding vector
            k: Number of neighbors to retrieve
            
        Returns:
            List of (id, distance, metadata) tuples
        """
        if self.index.ntotal == 0:
            logger.warning("Search called on empty index")
            return []
        
        # Ensure query is 2D array of float32
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        query_vector = query_vector.astype(np.float32)
        
        # Limit k to available vectors
        k = min(k, self.index.ntotal)
        
        # Perform search
        distances, indices = self.index.search(query_vector, k)
        
        # Build results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            # idx can be -1 if not enough results
            if idx == -1:
                continue
            
            id = self.index_to_id.get(int(idx))
            if id is None:
                logger.warning(f"FAISS index {idx} has no corresponding ID")
                continue
            
            metadata = self.metadata_store.get(id)
            results.append((id, float(dist), metadata))
        
        logger.debug(f"Search returned {len(results)} results")
        return results
    
    def save(self, path: str) -> None:
        """
        Save index and metadata to disk.
        
        Args:
            path: Directory path for saving index files
        """
        path_obj = Path(path)
        path_obj.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS index
        index_path = path_obj / "faiss.index"
        faiss.write_index(self.index, str(index_path))
        
        # Save metadata
        metadata_path = path_obj / "metadata.jsonl"
        self.metadata_store.save(str(metadata_path))
        
        # Save ID mappings
        mappings_path = path_obj / "mappings.json"
        with open(mappings_path, 'w', encoding='utf-8') as f:
            json.dump({
                "id_to_index": self.id_to_index,
                "index_to_id": {str(k): v for k, v in self.index_to_id.items()},
                "next_index": self.next_index,
                "dimension": self.dimension,
                "index_type": self.index_type
            }, f, indent=2)
        
        logger.info(f"Saved vector store to {path}")
    
    def load(self, path: str) -> None:
        """
        Load index and metadata from disk.
        
        Args:
            path: Directory path containing index files
        """
        path_obj = Path(path)
        
        # Load FAISS index
        index_path = path_obj / "faiss.index"
        self.index = faiss.read_index(str(index_path))
        
        # Load metadata
        metadata_path = path_obj / "metadata.jsonl"
        self.metadata_store.load(str(metadata_path))
        
        # Load ID mappings
        mappings_path = path_obj / "mappings.json"
        with open(mappings_path, 'r', encoding='utf-8') as f:
            mappings = json.load(f)
        
        self.id_to_index = mappings["id_to_index"]
        self.index_to_id = {int(k): v for k, v in mappings["index_to_id"].items()}
        self.next_index = mappings["next_index"]
        self.dimension = mappings["dimension"]
        self.index_type = mappings["index_type"]
        
        logger.info(
            f"Loaded vector store from {path}: "
            f"{self.index.ntotal} vectors, dimension={self.dimension}"
        )
