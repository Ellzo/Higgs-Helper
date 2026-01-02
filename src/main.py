#!/usr/bin/env python3
"""
Higgs-Helper CLI Entry Point

This module provides command-line interface for Higgs-Helper operations including
chunking documents, building search indices, querying the RAG system, and running
physics calculations.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional


def cmd_chunk(args: argparse.Namespace) -> int:
    """
    Execute the chunk command to process documents with physics-aware chunking.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    from src.rag.dataset.loader import DatasetLoader
    from src.rag.chunker import PhysicsAwareChunker
    
    input_dir = Path(args.input_dir)
    output_file = Path(args.output_file)
    
    if not input_dir.exists():
        print(f"Error: Input directory '{input_dir}' does not exist", file=sys.stderr)
        return 1
    
    # Initialize loader and chunker
    loader = DatasetLoader()
    chunker = PhysicsAwareChunker(
        chunk_size=args.chunk_size,
        overlap=args.overlap,
        min_chunk_size=args.min_chunk_size,
    )
    
    # Load documents
    print(f"Loading documents from '{input_dir}'...")
    try:
        documents = loader.load_from_directory(input_dir)
    except Exception as e:
        print(f"Error loading documents: {e}", file=sys.stderr)
        return 1
    
    if not documents:
        print("Warning: No documents found", file=sys.stderr)
        return 1
    
    print(f"Loaded {len(documents)} documents")
    
    # Chunk documents
    all_chunks = []
    for doc in documents:
        print(f"  Chunking: {doc.metadata.title or doc.source}")
        chunks = chunker.chunk_document(doc)
        all_chunks.extend(chunks)
    
    print(f"Created {len(all_chunks)} chunks")
    
    # Ensure output directory exists
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Write chunks to JSONL
    with open(output_file, "w", encoding="utf-8") as f:
        for chunk in all_chunks:
            chunk_dict = {
                "id": chunk.id,
                "text": chunk.text,
                "metadata": {
                    "source": chunk.metadata.source,
                    "source_id": chunk.metadata.source_id,
                    "section": chunk.metadata.section,
                    "chunk_index": chunk.metadata.chunk_index,
                    "chunk_type": chunk.metadata.chunk_type,
                    "tags": chunk.metadata.tags,
                    "start_char": chunk.metadata.start_char,
                    "end_char": chunk.metadata.end_char,
                    "has_latex": chunk.metadata.has_latex,
                    "has_code": chunk.metadata.has_code,
                    "code_language": chunk.metadata.code_language,
                    "physics_terms": chunk.metadata.physics_terms,
                    "detector_mentions": chunk.metadata.detector_mentions,
                    "particle_mentions": chunk.metadata.particle_mentions,
                },
            }
            f.write(json.dumps(chunk_dict, ensure_ascii=False) + "\n")
    
    print(f"Wrote chunks to '{output_file}'")
    
    # Print summary statistics
    print("\n--- Chunk Statistics ---")
    chunk_types = {}
    latex_count = 0
    code_count = 0
    
    for chunk in all_chunks:
        ct = chunk.metadata.chunk_type
        chunk_types[ct] = chunk_types.get(ct, 0) + 1
        if chunk.metadata.has_latex:
            latex_count += 1
        if chunk.metadata.has_code:
            code_count += 1
    
    for ct, count in sorted(chunk_types.items()):
        print(f"  {ct}: {count}")
    print(f"  Chunks with LaTeX: {latex_count}")
    print(f"  Chunks with code: {code_count}")
    
    return 0


def cmd_build_index(args: argparse.Namespace) -> int:
    """
    Execute the build-index command to create FAISS search index.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    from src.rag.embedder import GeminiEmbedder, MockEmbedder
    from src.rag.vector_store import FAISSVectorStore
    import os
    
    corpus_path = Path(args.corpus_path)
    output_path = Path(args.output_path)
    
    if not corpus_path.exists():
        print(f"Error: Corpus path '{corpus_path}' does not exist", file=sys.stderr)
        return 1
    
    # Determine if corpus is a directory or file
    if corpus_path.is_dir():
        # Look for chunks.jsonl in directory
        jsonl_files = list(corpus_path.glob("*.jsonl"))
        if not jsonl_files:
            print(f"Error: No JSONL files found in '{corpus_path}'", file=sys.stderr)
            return 1
        corpus_file = jsonl_files[0]
        print(f"Using corpus file: {corpus_file}")
    else:
        corpus_file = corpus_path
    
    # Initialize embedder
    use_mock = args.use_mock or os.getenv("GEMINI_API_KEY") is None
    
    if use_mock:
        print("Using MockEmbedder (deterministic hash-based embeddings)")
        embedder = MockEmbedder(dimension=768)
    else:
        print("Using GeminiEmbedder (requires GEMINI_API_KEY)")
        try:
            embedder = GeminiEmbedder(
                api_key=os.getenv("GEMINI_API_KEY"),
                batch_size=args.batch_size,
            )
        except Exception as e:
            print(f"Error initializing GeminiEmbedder: {e}", file=sys.stderr)
            print("Tip: Set GEMINI_API_KEY environment variable or use --use-mock", file=sys.stderr)
            return 1
    
    # Load chunks from JSONL
    print(f"Loading chunks from '{corpus_file}'...")
    chunks = []
    with open(corpus_file, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            
            try:
                chunk = json.loads(line)
                chunks.append(chunk)
            except json.JSONDecodeError as e:
                print(f"Warning: Skipping invalid JSON at line {line_num}: {e}", file=sys.stderr)
    
    if not chunks:
        print("Error: No valid chunks found", file=sys.stderr)
        return 1
    
    print(f"Loaded {len(chunks)} chunks")
    
    # Extract texts and prepare metadata
    chunk_ids = [chunk["id"] for chunk in chunks]
    chunk_texts = [chunk["text"] for chunk in chunks]
    chunk_metadata = [chunk.get("metadata", {}) for chunk in chunks]
    
    # Generate embeddings
    print(f"Generating embeddings for {len(chunk_texts)} chunks...")
    print("This may take a while for large corpora...")
    
    try:
        import numpy as np
        embeddings = embedder.embed_batch(chunk_texts)
        print(f"Generated embeddings: shape={embeddings.shape}")
    except Exception as e:
        print(f"Error generating embeddings: {e}", file=sys.stderr)
        return 1
    
    # Create vector store
    print(f"Building FAISS index (dimension={embedder.embedding_dim})...")
    vector_store = FAISSVectorStore(
        dimension=embedder.embedding_dim,
        index_type=args.index_type
    )
    
    # Add vectors to store
    vector_store.add_vectors(
        ids=chunk_ids,
        vectors=embeddings,
        metadata=chunk_metadata
    )
    
    # Save index to disk
    output_path.mkdir(parents=True, exist_ok=True)
    print(f"Saving index to '{output_path}'...")
    vector_store.save(str(output_path))
    
    print(f"\n✓ Successfully built search index!")
    print(f"  Total vectors: {len(chunk_ids)}")
    print(f"  Embedding dimension: {embedder.embedding_dim}")
    print(f"  Index type: {args.index_type}")
    print(f"  Output path: {output_path}")
    
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    """
    Execute the query command to ask questions using the RAG system.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    from src.rag.retriever import Retriever, PhysicsReranker
    from src.rag.vector_store import FAISSVectorStore
    from src.rag.embedder import MockEmbedder, GeminiEmbedder
    from src.rag.llm_client import MockLLMClient, GeminiClient
    from src.rag.rag_pipeline import RAGPipeline
    import os
    
    index_path = Path(args.index_path)
    
    if not index_path.exists():
        print(f"Error: Index path '{index_path}' does not exist", file=sys.stderr)
        print("Build an index first with: higgs-helper build-index", file=sys.stderr)
        return 1
    
    # Load vector store
    print(f"Loading index from '{index_path}'...")
    try:
        vector_store = FAISSVectorStore(dimension=768)
        vector_store.load(str(index_path))
        print(f"Loaded {vector_store.index.ntotal} vectors")
    except Exception as e:
        print(f"Error loading index: {e}", file=sys.stderr)
        return 1
    
    # Initialize embedder
    use_mock_embedder = args.use_mock_embedder or os.getenv("GEMINI_API_KEY") is None
    
    if use_mock_embedder:
        print("Using MockEmbedder")
        embedder = MockEmbedder(dimension=768)
    else:
        print("Using GeminiEmbedder")
        try:
            embedder = GeminiEmbedder(api_key=os.getenv("GEMINI_API_KEY"))
        except Exception as e:
            print(f"Error initializing GeminiEmbedder: {e}", file=sys.stderr)
            print("Falling back to MockEmbedder", file=sys.stderr)
            embedder = MockEmbedder(dimension=768)
    
    # Initialize LLM client
    use_mock_llm = args.use_mock_llm or os.getenv("GEMINI_API_KEY") is None
    
    if use_mock_llm:
        print("Using MockLLMClient")
        llm_client = MockLLMClient()
    else:
        print("Using GeminiClient")
        try:
            llm_client = GeminiClient(api_key=os.getenv("GEMINI_API_KEY"))
        except Exception as e:
            print(f"Error initializing GeminiClient: {e}", file=sys.stderr)
            print("Falling back to MockLLMClient", file=sys.stderr)
            llm_client = MockLLMClient()
    
    # Create retriever with re-ranker
    retriever = Retriever(vector_store, embedder, k=args.k)
    if args.rerank:
        retriever.reranker = PhysicsReranker()
    
    # Create RAG pipeline
    pipeline = RAGPipeline(retriever, llm_client)
    
    # Process query
    print(f"\nQuery: {args.question}\n")
    print("Generating response...\n")
    
    try:
        response = pipeline.query(args.question, k=args.k, rerank=args.rerank)
    except Exception as e:
        print(f"Error processing query: {e}", file=sys.stderr)
        return 1
    
    # Display results
    if not response.safety_check:
        print("⚠️  Safety Check Failed")
        print(f"Reason: {response.safety_message}\n")
    
    print("=" * 80)
    print("ANSWER")
    print("=" * 80)
    print(response.answer)
    print()
    
    # Display sources
    if response.sources:
        print("=" * 80)
        print("SOURCES")
        print("=" * 80)
        for i, source in enumerate(response.sources, 1):
            print(f"{i}. {source}")
        print()
    
    # Display chunk details if verbose
    if args.verbose and response.chunks:
        print("=" * 80)
        print("RETRIEVED CHUNKS")
        print("=" * 80)
        for i, chunk in enumerate(response.chunks, 1):
            chunk_id = chunk["id"]
            score = chunk.get("score", 0)
            rerank_score = chunk.get("rerank_score")
            chunk_type = chunk.get("metadata", {}).get("chunk_type", "unknown")
            
            print(f"\nChunk {i} (ID: {chunk_id})")
            print(f"  Type: {chunk_type}")
            print(f"  Score: {score:.4f}", end="")
            if rerank_score is not None:
                print(f" → Rerank: {rerank_score:.4f}")
            else:
                print()
            
            # Show snippet
            text = chunk.get("text", "")
            snippet = text[:200] + "..." if len(text) > 200 else text
            print(f"  Text: {snippet}")
        print()
    
    # Display metadata
    if args.verbose and response.metadata:
        print("=" * 80)
        print("METADATA")
        print("=" * 80)
        for key, value in response.metadata.items():
            print(f"  {key}: {value}")
        print()
    
    return 0


def cmd_calculate_mass(args: argparse.Namespace) -> int:
    """
    Execute the calculate-mass command to compute invariant mass from 4-vectors.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    from src.physics.parser import FourVectorParser
    from src.physics.calculations import invariant_mass
    
    # Get input code
    if args.input.startswith("@"):
        # Read from file
        file_path = Path(args.input[1:])
        if not file_path.exists():
            print(f"Error: File '{file_path}' does not exist", file=sys.stderr)
            return 1
        code = file_path.read_text()
    else:
        # Use as code snippet
        code = args.input
    
    # Parse 4-vectors
    parser = FourVectorParser()
    try:
        vectors = parser.parse(code, language="cpp")
    except Exception as e:
        print(f"Error parsing code: {e}", file=sys.stderr)
        return 1
    
    if not vectors:
        print("Error: No 4-vectors found in input", file=sys.stderr)
        return 1
    
    print(f"Found {len(vectors)} four-vector(s)")
    print()
    
    # Display individual vectors
    for i, vec in enumerate(vectors, 1):
        print(f"Vector {i}:")
        print(f"  Cartesian: (px={vec.px:.2f}, py={vec.py:.2f}, pz={vec.pz:.2f}, E={vec.E:.2f})")
        print(f"  Cylindrical: (pt={vec.pt():.2f}, η={vec.eta():.4f}, φ={vec.phi():.4f}, m={vec.mass():.2f})")
        print()
    
    # Calculate invariant mass
    try:
        mass = invariant_mass(vectors)
        print(f"Invariant mass: {mass:.4f} GeV/c²")
    except Exception as e:
        print(f"Error calculating invariant mass: {e}", file=sys.stderr)
        return 1
    
    return 0


def cmd_explain_code(args: argparse.Namespace) -> int:
    """
    Execute the explain-code command to explain physics code.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    from src.physics.code_explainer import explain_root_code
    
    # Get input code
    if args.code.startswith("@"):
        # Read from file
        file_path = Path(args.code[1:])
        if not file_path.exists():
            print(f"Error: File '{file_path}' does not exist", file=sys.stderr)
            return 1
        code = file_path.read_text()
    else:
        # Use as code snippet
        code = args.code
    
    # Generate explanation
    try:
        explanation = explain_root_code(code)
        print("=" * 80)
        print("CODE EXPLANATION")
        print("=" * 80)
        print()
        print(explanation)
        print()
    except Exception as e:
        print(f"Error explaining code: {e}", file=sys.stderr)
        return 1
    
    return 0


def cmd_translate_code(args: argparse.Namespace) -> int:
    """
    Execute the translate-code command to translate ROOT C++ to Python.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    from src.physics.code_explainer import translate_to_python
    
    # Get input code
    if args.code.startswith("@"):
        # Read from file
        file_path = Path(args.code[1:])
        if not file_path.exists():
            print(f"Error: File '{file_path}' does not exist", file=sys.stderr)
            return 1
        code = file_path.read_text()
    else:
        # Use as code snippet
        code = args.code
    
    # Translate code
    try:
        python_code = translate_to_python(code)
        print("=" * 80)
        print("PYTHON TRANSLATION")
        print("=" * 80)
        print()
        print(python_code)
        print()
    except Exception as e:
        print(f"Error translating code: {e}", file=sys.stderr)
        return 1
    
    return 0


def main() -> int:
    """
    Main CLI entry point for Higgs-Helper.
    
    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    parser = argparse.ArgumentParser(
        prog="higgs-helper",
        description="Higgs-Helper - Particle Physics RAG Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Chunk command
    chunk_parser = subparsers.add_parser(
        "chunk",
        help="Chunk documents with physics-aware processing"
    )
    chunk_parser.add_argument(
        "--input-dir",
        type=str,
        required=True,
        help="Directory containing documents to chunk"
    )
    chunk_parser.add_argument(
        "--output-file",
        type=str,
        required=True,
        help="Output JSONL file for chunked documents"
    )
    chunk_parser.add_argument(
        "--chunk-size",
        type=int,
        default=512,
        help="Target chunk size in characters (default: 512)"
    )
    chunk_parser.add_argument(
        "--overlap",
        type=int,
        default=50,
        help="Overlap between chunks in characters (default: 50)"
    )
    chunk_parser.add_argument(
        "--min-chunk-size",
        type=int,
        default=100,
        help="Minimum chunk size in characters (default: 100)"
    )
    chunk_parser.set_defaults(func=cmd_chunk)
    
    # Build-index command
    index_parser = subparsers.add_parser(
        "build-index",
        help="Build FAISS search index from chunked documents"
    )
    index_parser.add_argument(
        "--corpus-path",
        type=str,
        required=True,
        help="Path to corpus directory or JSONL file"
    )
    index_parser.add_argument(
        "--output-path",
        type=str,
        required=True,
        help="Output directory for index files"
    )
    index_parser.add_argument(
        "--use-mock",
        action="store_true",
        help="Use mock embedder (deterministic, no API key needed)"
    )
    index_parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Batch size for embedding generation (default: 100)"
    )
    index_parser.add_argument(
        "--index-type",
        type=str,
        choices=["Flat", "FlatIP"],
        default="Flat",
        help="FAISS index type (default: Flat = L2 distance)"
    )
    index_parser.set_defaults(func=cmd_build_index)
    
    # Query command
    query_parser = subparsers.add_parser(
        "query",
        help="Query the RAG system"
    )
    query_parser.add_argument(
        "--question",
        type=str,
        required=True,
        help="Question to ask the system"
    )
    query_parser.add_argument(
        "--index-path",
        type=str,
        required=True,
        help="Path to FAISS index directory"
    )
    query_parser.add_argument(
        "--k",
        type=int,
        default=5,
        help="Number of chunks to retrieve (default: 5)"
    )
    query_parser.add_argument(
        "--rerank",
        action="store_true",
        default=True,
        help="Apply physics-aware re-ranking (default: True)"
    )
    query_parser.add_argument(
        "--no-rerank",
        action="store_false",
        dest="rerank",
        help="Disable re-ranking"
    )
    query_parser.add_argument(
        "--use-mock-embedder",
        action="store_true",
        help="Use mock embedder (no API key needed)"
    )
    query_parser.add_argument(
        "--use-mock-llm",
        action="store_true",
        help="Use mock LLM (no API key needed)"
    )
    query_parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed chunk and metadata information"
    )
    query_parser.set_defaults(func=cmd_query)
    
    # Calculate-mass command
    mass_parser = subparsers.add_parser(
        "calculate-mass",
        help="Calculate invariant mass from 4-vectors"
    )
    mass_parser.add_argument(
        "--input",
        type=str,
        help="Code snippet or file containing 4-vectors"
    )
    
    # Explain-code command
    explain_parser = subparsers.add_parser(
        "explain-code",
        help="Explain ROOT/physics code"
    )
    explain_parser.add_argument(
        "--code",
        type=str,
        required=True,
        help="Code snippet to explain"
    )
    explain_parser.add_argument(
        "--language",
        type=str,
        choices=["cpp", "python"],
        default="cpp",
        help="Code language (default: cpp)"
    )
    
    # Translate-code command
    translate_parser = subparsers.add_parser(
        "translate-code",
        help="Translate ROOT C++ to Python"
    )
    translate_parser.add_argument(
        "--code",
        type=str,
        required=True,
        help="ROOT C++ code to translate"
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Execute the command
    if args.command == "chunk":
        return cmd_chunk(args)
    elif args.command == "build-index":
        return cmd_build_index(args)
    elif args.command == "query":
        return cmd_query(args)
    elif args.command == "calculate-mass":
        return cmd_calculate_mass(args)
    elif args.command == "explain-code":
        return cmd_explain_code(args)
    elif args.command == "translate-code":
        return cmd_translate_code(args)
    else:
        print(f"Command '{args.command}' is not recognized")
        return 1


if __name__ == "__main__":
    sys.exit(main())
