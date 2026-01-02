"""
Retriever Module

This module implements document retrieval with physics-aware re-ranking
to improve relevance for particle physics queries.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import re
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """A chunk retrieved from the vector store with relevance score."""
    
    id: str
    text: str
    metadata: Dict[str, Any]
    score: float
    rerank_score: Optional[float] = None


class Retriever:
    """
    Basic retriever using vector similarity search.
    
    Retrieves relevant chunks from the vector store based on
    semantic similarity to the query.
    """
    
    def __init__(
        self,
        vector_store: Any,
        embedder: Any,
        k: int = 10
    ):
        """
        Initialize retriever.
        
        Args:
            vector_store: Vector store instance
            embedder: Embedder instance
            k: Number of chunks to retrieve
        """
        self.vector_store = vector_store
        self.embedder = embedder
        self.k = k
    
    def retrieve(self, query: str, k: Optional[int] = None) -> List[RetrievedChunk]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: User query string
            k: Number of chunks to retrieve (overrides default)
            
        Returns:
            List of retrieved chunks with scores
        """
        if not query.strip():
            logger.warning("Empty query provided")
            return []
        
        k = k or self.k
        
        # Embed the query
        query_embedding = self._embed_query(query)
        
        # Search vector store
        results = self.vector_store.search(query_embedding, k=k)
        
        # Convert to RetrievedChunk objects
        chunks = []
        for chunk_id, distance, metadata in results:
            # Convert distance to similarity score (lower distance = higher similarity)
            # For L2 distance, use inverse
            score = 1.0 / (1.0 + distance)
            
            chunk = RetrievedChunk(
                id=chunk_id,
                text=metadata.get("text", ""),
                metadata=metadata,
                score=score
            )
            chunks.append(chunk)
        
        logger.info(f"Retrieved {len(chunks)} chunks for query")
        return chunks
    
    def _embed_query(self, query: str) -> np.ndarray:
        """Convert query to embedding vector."""
        return self.embedder.embed_text(query)
    
    def _fetch_chunks(self, ids: List[str]) -> List[RetrievedChunk]:
        """Fetch chunk objects from metadata store."""
        metadata_list = self.vector_store.metadata_store.get_batch(ids)
        
        chunks = []
        for chunk_id, metadata in zip(ids, metadata_list):
            if metadata is None:
                logger.warning(f"Metadata not found for chunk ID: {chunk_id}")
                continue
            
            chunk = RetrievedChunk(
                id=chunk_id,
                text=metadata.get("text", ""),
                metadata=metadata,
                score=0.0  # No score when fetching directly
            )
            chunks.append(chunk)
        
        return chunks


class PhysicsReranker:
    """
    Physics-aware re-ranker for retrieved chunks.
    
    Boosts chunks that are more relevant for physics queries based on:
    - Presence of LaTeX mathematical expressions
    - Code blocks (especially ROOT)
    - Detector-specific terminology
    - Physics processes and particle names
    """
    
    def __init__(
        self,
        latex_boost: float = 1.2,
        code_boost: float = 1.15,
        detector_boost: float = 1.1
    ):
        """
        Initialize re-ranker.
        
        Args:
            latex_boost: Boost factor for LaTeX content
            code_boost: Boost factor for code content
            detector_boost: Boost factor for detector terms
        """
        self.latex_boost = latex_boost
        self.code_boost = code_boost
        self.detector_boost = detector_boost
    
    def rerank(
        self,
        query: str,
        chunks: List[RetrievedChunk]
    ) -> List[RetrievedChunk]:
        """
        Re-rank chunks based on physics-specific relevance.
        
        Args:
            query: Original query
            chunks: Retrieved chunks to re-rank
            
        Returns:
            Re-ranked list of chunks
        """
        if not chunks:
            return chunks
        
        query_lower = query.lower()
        
        # Apply boosts
        for chunk in chunks:
            boosts = []
            
            # Check for LaTeX/math queries
            if self._needs_math(query_lower):
                if chunk.metadata.get("has_latex", False):
                    boosts.append(self.latex_boost)
            
            # Check for code/ROOT queries  
            if self._needs_code(query_lower):
                if chunk.metadata.get("has_code", False):
                    boosts.append(self.code_boost)
            
            # Check for detector-specific queries
            if self._mentions_detector(query_lower):
                detector_mentions = chunk.metadata.get("detector_mentions", [])
                if detector_mentions:
                    boosts.append(self.detector_boost)
            
            # Calculate final score
            chunk.rerank_score = self._calculate_final_score(chunk, boosts)
        
        # Sort by rerank score
        ranked_chunks = sorted(chunks, key=lambda c: c.rerank_score, reverse=True)
        
        logger.info(f"Re-ranked {len(chunks)} chunks")
        return ranked_chunks
    
    def _needs_math(self, query: str) -> bool:
        """Check if query needs mathematical content."""
        math_keywords = [
            "equation", "formula", "calculate", "mass", "energy",
            "momentum", "cross section", "decay", "width", "lagrangian",
            "derivative", "integral", "matrix", "eigenvalue"
        ]
        return any(keyword in query for keyword in math_keywords)
    
    def _needs_code(self, query: str) -> bool:
        """Check if query needs code content."""
        code_keywords = [
            "code", "root", "script", "program", "function", "class",
            "implement", "example", "how to", "tutorial", "python",
            "c++", "uproot", "awkward", "histogram", "tree"
        ]
        return any(keyword in query for keyword in code_keywords)
    
    def _mentions_detector(self, query: str) -> bool:
        """Check if query mentions specific detectors."""
        detectors = ["atlas", "cms", "lhcb", "alice", "cdf", "d0", "belle"]
        return any(detector in query for detector in detectors)
    
    def _calculate_final_score(self, chunk: RetrievedChunk, boosts: List[float]) -> float:
        """Calculate final score with all boosts applied."""
        base_score = chunk.score
        
        # Multiply all boosts
        boost_factor = 1.0
        for boost in boosts:
            boost_factor *= boost
        
        return base_score * boost_factor
