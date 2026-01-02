"""
Prompt Templates Module

This module contains prompt templates for the RAG pipeline, including
system instructions and various query templates for different use cases.
"""

from typing import List, Dict, Any


# System instruction for Higgs-Helper
SYSTEM_INSTRUCTION = """You are Higgs-Helper, a particle-physics research assistant. You help physicists understand complex concepts, analyze data, and work with particle physics code.

Key behaviors:
- Use retrieved context faithfully and cite chunk IDs for factual claims
- For physics calculations, show step-by-step arithmetic and formulas
- For code-related queries, identify the language (ROOT C++ or Python) and suggest modern Python equivalents using uproot/awkward/coffea when appropriate
- Be conservative with calculations and double-check arithmetic explicitly
- If a query asks for unsafe, illegal, or non-physics instructions, refuse politely
- When unsure, acknowledge uncertainty rather than making up information
- Explain technical concepts clearly, adapting to the user's apparent level

You have access to documentation about:
- Particle physics theory and Standard Model
- Detector systems (ATLAS, CMS, LHCb, etc.)
- ROOT data analysis framework
- Modern Python tools for HEP (uproot, awkward, vector, coffea)
- Four-vector mathematics and kinematics
- Common physics calculations and formulas"""


# Main RAG prompt template
RAG_PROMPT_TEMPLATE = """Retrieved context:
{context}

User query:
{query}

Constraints:
- Use only the retrieved context for factual claims
- Include chunk_id citations using the format (source: chunk_id)
- Be conservative with calculations and show your work
- If the context doesn't contain relevant information, say so clearly
- For physics formulas, use LaTeX notation when appropriate"""


# Physics calculation-focused prompt
PHYSICS_CALC_PROMPT = """Retrieved context:
{context}

User query: {query}

This appears to be a physics calculation query. Please:
1. Identify all relevant formulas from the context
2. Show step-by-step calculations with units
3. Double-check arithmetic at each step
4. Cite the source chunks for any formulas used
5. State any assumptions clearly

Remember to use proper notation:
- Four-vectors: (px, py, pz, E) or (pt, η, φ, m)
- Invariant mass: M = √((∑E)² - (∑p)²)
- Delta R: ΔR = √(Δη² + Δφ²)"""


# Code explanation/translation prompt
CODE_EXPLAIN_PROMPT = """Retrieved context:
{context}

User query: {query}

This appears to be a code-related query. Please:
1. Identify the programming language (ROOT C++, Python, etc.)
2. Explain what the code does in clear language
3. If it's ROOT C++, suggest modern Python equivalents using:
   - uproot for reading ROOT files
   - awkward for array operations
   - vector for four-vector operations
   - coffea for analysis workflows
4. Highlight any common pitfalls or gotchas
5. Cite relevant examples from the context

Example translations:
- TLorentzVector → vector.MomentumObject4D
- TTree::Draw → uproot + awkward array operations
- TH1 → matplotlib + hist or boost_histogram"""


# Safety refusal message
SAFETY_REFUSAL = """I appreciate your interest, but I cannot provide assistance with that request. 

As Higgs-Helper, I'm designed to help with:
- Particle physics research and education
- Data analysis for high-energy physics
- Understanding detector systems and experimental techniques
- Working with physics code (ROOT, Python, etc.)
- Calculating physics quantities and interpreting results

If you have a physics-related question, I'd be happy to help with that instead!"""


def format_rag_prompt(query: str, chunks: List[Dict[str, Any]], template: str = RAG_PROMPT_TEMPLATE) -> str:
    """
    Format a RAG prompt with retrieved chunks.
    
    Args:
        query: User query string
        chunks: List of retrieved chunk dictionaries
        template: Prompt template to use
        
    Returns:
        Formatted prompt string
    """
    # Format context from chunks
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        chunk_id = chunk.get("id", f"chunk_{i}")
        text = chunk.get("text", "")
        source = chunk.get("metadata", {}).get("source", "unknown")
        chunk_type = chunk.get("metadata", {}).get("chunk_type", "general")
        
        context_part = f"""--- Chunk {i} (ID: {chunk_id}, Type: {chunk_type}, Source: {source}) ---
{text}
"""
        context_parts.append(context_part)
    
    context = "\n".join(context_parts)
    
    # Format the complete prompt
    return template.format(context=context, query=query)


def format_context_only(chunks: List[Dict[str, Any]]) -> str:
    """
    Format just the context part for custom prompt building.
    
    Args:
        chunks: List of retrieved chunk dictionaries
        
    Returns:
        Formatted context string
    """
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        chunk_id = chunk.get("id", f"chunk_{i}")
        text = chunk.get("text", "")
        metadata = chunk.get("metadata", {})
        
        # Include relevant metadata in context
        meta_str = f"ID: {chunk_id}"
        if "source" in metadata:
            meta_str += f", Source: {metadata['source']}"
        if "chunk_type" in metadata:
            meta_str += f", Type: {metadata['chunk_type']}"
        if "section" in metadata:
            meta_str += f", Section: {metadata['section']}"
        
        context_part = f"""[{meta_str}]
{text}
"""
        context_parts.append(context_part)
    
    return "\n---\n".join(context_parts)


def select_prompt_template(query: str) -> str:
    """
    Select appropriate prompt template based on query content.
    
    Args:
        query: User query string
        
    Returns:
        Selected prompt template
    """
    query_lower = query.lower()
    
    # Check for calculation queries
    calc_keywords = ["calculate", "compute", "mass", "energy", "momentum", 
                     "cross section", "decay", "formula", "equation"]
    if any(keyword in query_lower for keyword in calc_keywords):
        return PHYSICS_CALC_PROMPT
    
    # Check for code queries
    code_keywords = ["code", "root", "script", "program", "implement",
                     "translate", "python", "c++", "function", "class"]
    if any(keyword in query_lower for keyword in code_keywords):
        return CODE_EXPLAIN_PROMPT
    
    # Default to general RAG template
    return RAG_PROMPT_TEMPLATE


def create_chat_message(role: str, content: str) -> Dict[str, str]:
    """
    Create a chat message dict for LLM API.
    
    Args:
        role: Message role ('user', 'assistant', 'system')
        content: Message content
        
    Returns:
        Message dictionary
    """
    return {"role": role, "content": content}


def build_chat_history(
    messages: List[Dict[str, str]],
    max_messages: int = 10
) -> List[Dict[str, str]]:
    """
    Build chat history with length limit.
    
    Args:
        messages: List of message dictionaries
        max_messages: Maximum number of messages to keep
        
    Returns:
        Truncated message list
    """
    if len(messages) <= max_messages:
        return messages
    
    # Keep system message if present
    if messages and messages[0].get("role") == "system":
        return [messages[0]] + messages[-(max_messages-1):]
    
    return messages[-max_messages:]
