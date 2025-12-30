"""
LLM Client Module

This module provides abstract and concrete implementations for interacting
with Large Language Models, with primary support for Google's Gemini API.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Iterator
import os
import time
import logging

logger = logging.getLogger(__name__)

# Try to import google.generativeai
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logger.warning("google-generativeai not installed. GeminiClient will not be available.")


class LLMClient(ABC):
    """Abstract base class for LLM clients."""
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate text from a prompt.
        
        Args:
            prompt: Input prompt
            system_instruction: Optional system instruction
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text
        """
        pass
    
    @abstractmethod
    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> Iterator[str]:
        """
        Generate text as a stream.
        
        Args:
            prompt: Input prompt
            system_instruction: Optional system instruction
            **kwargs: Additional generation parameters
            
        Yields:
            Text chunks
        """
        pass
    
    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Text to count
            
        Returns:
            Token count
        """
        pass


class GeminiClient(LLMClient):
    """
    Gemini API client for text generation.
    
    Supports both regular and streaming generation with Gemini models.
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-2.0-flash-exp",
        max_retries: int = 3,
        retry_delay: float = 1.0,
        temperature: float = 0.7,
        top_p: float = 0.95,
        top_k: int = 40,
        max_output_tokens: int = 2048,
    ):
        """
        Initialize Gemini client.
        
        Args:
            api_key: Gemini API key (or from GEMINI_API_KEY environment variable)
            model: Gemini model name
            max_retries: Maximum number of retry attempts
            retry_delay: Initial delay between retries (exponential backoff)
            temperature: Sampling temperature (0.0 to 1.0)
            top_p: Nucleus sampling threshold
            top_k: Top-k sampling parameter
            max_output_tokens: Maximum tokens in response
            
        Raises:
            ImportError: If google-generativeai is not installed
            ValueError: If API key is not provided
        """
        if not GENAI_AVAILABLE:
            raise ImportError(
                "google-generativeai not installed. "
                "Install with: pip install google-generativeai"
            )
        
        # Get API key
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Gemini API key is required. Provide via api_key parameter "
                "or GEMINI_API_KEY environment variable."
            )
        
        # Configure API
        genai.configure(api_key=self.api_key)
        
        # Store configuration
        self.model_name = model
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Generation config
        self.generation_config = {
            "temperature": temperature,
            "top_p": top_p,
            "top_k": top_k,
            "max_output_tokens": max_output_tokens,
        }
        
        logger.info(f"Initialized GeminiClient with model: {model}")
    
    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate text from a prompt.
        
        Args:
            prompt: Input prompt
            system_instruction: Optional system instruction
            **kwargs: Override generation parameters
            
        Returns:
            Generated text
        """
        # Merge generation config with overrides
        gen_config = {**self.generation_config, **kwargs}
        
        # Create model with system instruction if provided
        model_kwargs = {"model_name": self.model_name}
        if system_instruction:
            model_kwargs["system_instruction"] = system_instruction
        
        model = genai.GenerativeModel(**model_kwargs)
        
        # Generate with retry logic
        for attempt in range(self.max_retries):
            try:
                response = model.generate_content(
                    prompt,
                    generation_config=gen_config
                )
                
                # Extract text from response
                if hasattr(response, 'text'):
                    return response.text
                elif hasattr(response, 'parts'):
                    return ''.join(part.text for part in response.parts)
                else:
                    logger.warning(f"Unexpected response format: {response}")
                    return str(response)
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Generation attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"Generation failed after {self.max_retries} attempts: {e}")
                    raise
        
        return ""  # Should not reach here
    
    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> Iterator[str]:
        """
        Generate text as a stream.
        
        Args:
            prompt: Input prompt
            system_instruction: Optional system instruction
            **kwargs: Override generation parameters
            
        Yields:
            Text chunks
        """
        # Merge generation config with overrides
        gen_config = {**self.generation_config, **kwargs}
        
        # Create model with system instruction if provided
        model_kwargs = {"model_name": self.model_name}
        if system_instruction:
            model_kwargs["system_instruction"] = system_instruction
        
        model = genai.GenerativeModel(**model_kwargs)
        
        # Generate with streaming
        try:
            response = model.generate_content(
                prompt,
                generation_config=gen_config,
                stream=True
            )
            
            for chunk in response:
                if hasattr(chunk, 'text'):
                    yield chunk.text
                elif hasattr(chunk, 'parts'):
                    for part in chunk.parts:
                        if hasattr(part, 'text'):
                            yield part.text
        
        except Exception as e:
            logger.error(f"Streaming generation failed: {e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Text to count
            
        Returns:
            Token count (approximate)
        """
        try:
            model = genai.GenerativeModel(model_name=self.model_name)
            result = model.count_tokens(text)
            return result.total_tokens
        except Exception as e:
            logger.warning(f"Token counting failed: {e}. Using approximation.")
            # Rough approximation: 1 token ≈ 4 characters
            return len(text) // 4


class MockLLMClient(LLMClient):
    """
    Mock LLM client for testing.
    
    Returns deterministic responses without making API calls.
    """
    
    def __init__(self, response_prefix: str = "Mock response: "):
        """
        Initialize mock client.
        
        Args:
            response_prefix: Prefix for mock responses
        """
        self.response_prefix = response_prefix
        logger.info("Initialized MockLLMClient")
    
    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate mock response."""
        # Extract key info from prompt
        lines = prompt.split('\n')
        query_line = next((l for l in lines if 'query' in l.lower()), "the query")
        
        response = f"""{self.response_prefix}

I received your query and would provide a detailed answer here based on the retrieved context.

Query understood: {query_line}
System instruction: {"Yes" if system_instruction else "No"}

This is a mock response for testing purposes."""
        
        return response
    
    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> Iterator[str]:
        """Generate mock streaming response."""
        response = self.generate(prompt, system_instruction, **kwargs)
        
        # Split into words and yield
        words = response.split()
        for word in words:
            yield word + " "
            time.sleep(0.01)  # Simulate streaming delay
    
    def count_tokens(self, text: str) -> int:
        """Count tokens (rough approximation)."""
        return len(text) // 4
