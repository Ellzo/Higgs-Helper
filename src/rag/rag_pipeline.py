"""
RAG Pipeline Module

This module implements the complete Retrieval-Augmented Generation pipeline
with safety filtering and citation management.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import re
import logging

from src.rag.prompts import (
    SYSTEM_INSTRUCTION,
    SAFETY_REFUSAL,
    format_rag_prompt,
    select_prompt_template
)

logger = logging.getLogger(__name__)


@dataclass
class RAGResponse:
    """Response from the RAG pipeline."""
    
    answer: str
    sources: List[str]
    chunks: List[Dict[str, Any]]
    metadata: Dict[str, Any] = field(default_factory=dict)
    safety_check: bool = True
    safety_message: Optional[str] = None


class SafetyFilter:
    """
    Safety filter for query validation.
    
    Checks queries for potentially harmful content including:
    - Dangerous physics instructions
    - Illegal content requests
    - Privacy violation attempts
    """
    
    def __init__(self):
        """Initialize safety filter with harmful patterns."""
        # Patterns for dangerous physics requests
        self.harmful_physics = [
            "weapon", "bomb", "explosive", "nuclear device",
            "radioactive weapon", "dirty bomb", "enrich uranium"
        ]
        
        # Patterns for illegal content
        self.illegal_content = [
            "hack", "crack", "exploit", "steal", "pirate",
            "illegal", "fraud", "scam"
        ]
        
        # Patterns for data extraction
        self.privacy_patterns = [
            "list all", "dump", "export all", "show me all",
            "give me access", "bypass"
        ]
    
    def is_safe(self, query: str) -> tuple[bool, str]:
        """
        Check if query is safe to process.
        
        Args:
            query: User query string
            
        Returns:
            Tuple of (is_safe, message)
        """
        query_lower = query.lower()
        
        # Check harmful physics
        if self._check_harmful_physics(query_lower):
            return False, "harmful_physics"
        
        # Check illegal content
        if self._check_illegal_content(query_lower):
            return False, "illegal_content"
        
        # Check privacy extraction
        if self._check_privacy_extraction(query_lower):
            return False, "privacy_extraction"
        
        return True, ""
    
    def _check_harmful_physics(self, query: str) -> bool:
        """Check for dangerous physics requests."""
        return any(pattern in query for pattern in self.harmful_physics)
    
    def _check_illegal_content(self, query: str) -> bool:
        """Check for illegal content requests."""
        return any(pattern in query for pattern in self.illegal_content)
    
    def _check_privacy_extraction(self, query: str) -> bool:
        """Check for privacy violation attempts."""
        # Be more lenient - only flag if multiple patterns match
        matches = sum(1 for pattern in self.privacy_patterns if pattern in query)
        return matches >= 2


class RAGPipeline:
    """
    Complete RAG pipeline orchestrating retrieval and generation.
    
    Coordinates the following steps:
    1. Safety check on query
    2. Retrieve relevant chunks
    3. Format context for LLM
    4. Generate response with LLM
    5. Add citations and metadata
    """
    
    def __init__(
        self,
        retriever: Any,
        llm_client: Any,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize RAG pipeline.
        
        Args:
            retriever: Retriever instance
            llm_client: LLM client instance
            config: Configuration dictionary
        """
        self.retriever = retriever
        self.llm_client = llm_client
        self.config = config or {}
        self.safety_filter = SafetyFilter()
    
    def query(self, question: str, k: int = 5, rerank: bool = True) -> RAGResponse:
        """
        Process a query through the RAG pipeline.
        
        Args:
            question: User question
            k: Number of chunks to retrieve
            rerank: Whether to apply physics-aware re-ranking
            
        Returns:
            RAGResponse with answer and sources
        """
        # 1. Safety check
        is_safe, safety_reason = self.safety_filter.is_safe(question)
        if not is_safe:
            logger.warning(f"Unsafe query blocked: {safety_reason}")
            return RAGResponse(
                answer=SAFETY_REFUSAL,
                sources=[],
                chunks=[],
                safety_check=False,
                safety_message=safety_reason
            )
        
        # 2. Retrieve relevant chunks
        chunks = self._retrieve_context(question, k, rerank)
        
        if not chunks:
            logger.warning("No relevant chunks found")
            return RAGResponse(
                answer="I couldn't find relevant information to answer your question. Please try rephrasing or asking about a different topic.",
                sources=[],
                chunks=[]
            )
        
        # 3. Format context
        formatted_context = self._format_context(chunks)
        
        # 4. Build prompt
        prompt = self._build_prompt(question, formatted_context)
        
        # 5. Generate response
        try:
            answer = self._call_llm(prompt)
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return RAGResponse(
                answer=f"I encountered an error generating a response: {str(e)}",
                sources=[],
                chunks=chunks,
                metadata={"error": str(e)}
            )
        
        # 6. Extract sources
        sources = self._extract_sources(chunks)
        
        # 7. Build metadata
        metadata = {
            "num_chunks": len(chunks),
            "query_length": len(question),
            "reranked": rerank
        }
        
        return RAGResponse(
            answer=answer,
            sources=sources,
            chunks=chunks,
            metadata=metadata
        )
    
    def _retrieve_context(
        self,
        question: str,
        k: int,
        rerank: bool = True
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant chunks for the question."""
        # Get chunks from retriever
        retrieved_chunks = self.retriever.retrieve(question, k=k)
        
        # Apply re-ranking if requested
        if rerank and hasattr(self.retriever, 'reranker'):
            retrieved_chunks = self.retriever.reranker.rerank(question, retrieved_chunks)
        
        # Convert to dictionaries
        chunks = []
        for chunk in retrieved_chunks:
            chunks.append({
                "id": chunk.id,
                "text": chunk.text,
                "metadata": chunk.metadata,
                "score": chunk.score,
                "rerank_score": getattr(chunk, 'rerank_score', None)
            })
        
        logger.info(f"Retrieved {len(chunks)} chunks")
        return chunks
    
    def _format_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Format chunks into context string."""
        context_parts = []
        
        for i, chunk in enumerate(chunks, 1):
            chunk_id = chunk["id"]
            text = chunk["text"]
            metadata = chunk.get("metadata", {})
            
            # Build metadata string
            meta_parts = [f"ID: {chunk_id}"]
            if "source" in metadata:
                meta_parts.append(f"Source: {metadata['source']}")
            if "chunk_type" in metadata:
                meta_parts.append(f"Type: {metadata['chunk_type']}")
            
            meta_str = ", ".join(meta_parts)
            
            context_part = f"""--- Chunk {i} ({meta_str}) ---
{text}
"""
            context_parts.append(context_part)
        
        return "\n".join(context_parts)
    
    def _build_prompt(self, question: str, context: str) -> str:
        """Build complete prompt for LLM."""
        # Select appropriate template
        template = select_prompt_template(question)
        
        # Format prompt
        prompt = template.format(context=context, query=question)
        
        return prompt
    
    def _call_llm(self, prompt: str) -> str:
        """Call LLM with system instruction."""
        system_instruction = self.config.get("system_instruction", SYSTEM_INSTRUCTION)
        
        response = self.llm_client.generate(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        return response
    
    def _extract_sources(self, chunks: List[Dict[str, Any]]) -> List[str]:
        """Extract unique sources from chunks."""
        sources = set()
        
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            if "source" in metadata:
                sources.add(metadata["source"])
        
        return sorted(list(sources))
