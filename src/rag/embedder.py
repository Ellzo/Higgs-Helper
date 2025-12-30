"""
Embedding Generation Module

This module provides abstract and concrete implementations for generating
text embeddings, with primary support for Gemini embeddings and mock
embeddings for testing.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
import numpy as np
import os
import time
import logging

logger = logging.getLogger(__name__)

# Try to import google.generativeai, but make it optional
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logger.warning("google-generativeai not installed. GeminiEmbedder will not be available.")


class Embedder(ABC):
    """Abstract base class for text embedding generation."""
    
    @abstractmethod
    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as numpy array
        """
        pass
    
    @abstractmethod
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a batch of texts.
        
        Args:
            texts: List of input texts
            
        Returns:
            2D numpy array of embeddings (n_texts, embedding_dim)
        """
        pass
    
    @property
    @abstractmethod
    def embedding_dim(self) -> int:
        """Return the dimensionality of embeddings."""
        pass


class GeminiEmbedder(Embedder):
    """
    Embedder using Google's Gemini API.
    
    This embedder generates high-quality text embeddings using the
    Gemini embedding models with automatic retry logic and rate limiting.
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "models/embedding-001",
        max_retries: int = 3,
        retry_delay: float = 1.0,
        batch_size: int = 100,
    ):
        """
        Initialize Gemini embedder.
        
        Args:
            api_key: Gemini API key (or from GEMINI_API_KEY environment variable)
            model: Gemini embedding model name
            max_retries: Maximum number of retry attempts for failed requests
            retry_delay: Initial delay between retries (exponential backoff)
            batch_size: Maximum batch size for API requests
        
        Raises:
            ImportError: If google-generativeai is not installed
            ValueError: If API key is not provided
        """
        if not GENAI_AVAILABLE:
            raise ImportError(
                "google-generativeai not installed. "
                "Install with: pip install google-generativeai"
            )
        
        # Get API key from parameter or environment
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Gemini API key required. "
                "Provide via api_key parameter or GEMINI_API_KEY environment variable."
            )
        
        self.model = model
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.batch_size = batch_size
        
        # Configure Gemini client
        genai.configure(api_key=self.api_key)
        
        # Cache embedding dimension
        self._embedding_dim = 768  # Default for embedding-001
        
        logger.info(f"Initialized GeminiEmbedder with model={model}")
    
    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as numpy array
            
        Raises:
            Exception: If API request fails after all retries
        """
        embeddings = self.embed_batch([text])
        return embeddings[0]
    
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a batch of texts with retry logic.
        
        Args:
            texts: List of input texts
            
        Returns:
            2D numpy array of embeddings (n_texts, embedding_dim)
            
        Raises:
            Exception: If API request fails after all retries
        """
        if not texts:
            return np.array([])
        
        all_embeddings = []
        
        # Process in batches to respect API limits
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            
            # Retry logic for this batch
            for attempt in range(self.max_retries):
                try:
                    # Call Gemini API
                    result = genai.embed_content(
                        model=self.model,
                        content=batch,
                        task_type="retrieval_document",
                    )
                    
                    # Extract embeddings
                    batch_embeddings = [np.array(emb) for emb in result['embedding']]
                    all_embeddings.extend(batch_embeddings)
                    
                    logger.debug(f"Embedded batch {i // self.batch_size + 1} ({len(batch)} texts)")
                    break  # Success
                    
                except Exception as e:
                    wait_time = self.retry_delay * (2 ** attempt)
                    
                    if attempt < self.max_retries - 1:
                        logger.warning(
                            f"Embedding attempt {attempt + 1} failed: {e}. "
                            f"Retrying in {wait_time}s..."
                        )
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Embedding failed after {self.max_retries} attempts: {e}")
                        raise
        
        return np.array(all_embeddings)
    
    @property
    def embedding_dim(self) -> int:
        """Return the dimensionality of embeddings."""
        return self._embedding_dim


class MockEmbedder(Embedder):
    """
    Mock embedder for testing.
    
    Generates deterministic random embeddings without external API calls.
    Useful for testing and development without API keys.
    """
    
    def __init__(self, dimension: int = 768, seed: int = 42):
        """
        Initialize mock embedder.
        
        Args:
            dimension: Embedding dimension
            seed: Random seed for reproducibility
        """
        self.dimension = dimension
        self.seed = seed
        self._rng = np.random.RandomState(seed)
    
    def embed_text(self, text: str) -> np.ndarray:
        """Generate mock embedding for single text."""
        # Use hash of text for deterministic generation
        text_hash = hash(text) % (2**32)
        rng = np.random.RandomState(text_hash)
        embedding = rng.randn(self.dimension)
        # Normalize to unit vector
        normalized = embedding / np.linalg.norm(embedding)
        return normalized.astype(np.float32)
    
    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """Generate mock embeddings for batch of texts."""
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        return np.array([self.embed_text(text) for text in texts], dtype=np.float32)
    
    @property
    def embedding_dim(self) -> int:
        """Return embedding dimension."""
        return self.dimension
