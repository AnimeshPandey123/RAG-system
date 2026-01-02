"""RAG service for question answering."""

import yaml
import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
from langchain_core.documents import Document

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.chunking import TokenizerChunker
from src.retrieval.vector_store import VectorStore
from src.retrieval.retriever import BaseRetriever, PerSubQuestionRetriever
from src.generation.synthesizer import BaselineGenerator, ProvenanceAwareGenerator
from src.generation.executor import ExecutableDecompositionGenerator
from src.decomposition.planner import QueryPlanner


def _convert_document_to_dict(doc: Document) -> Dict[str, Any]:
    """Convert LangChain Document to dictionary for JSON serialization."""
    return {
        'page_content': doc.page_content,
        'metadata': doc.metadata
    }


def _convert_sub_questions_to_dicts(sub_questions) -> List[Dict[str, Any]]:
    """Convert SubQuestion objects to dictionary format."""
    return [
        {
            "dimension": sq.dimension,
            "sub_question": sq.sub_question,
            "expected_evidence_type": sq.expected_evidence_type,
            "stop_condition": sq.stop_condition,
            "order": sq.order
        }
        for sq in sub_questions
    ]


def _create_query_planner(config: Dict[str, Any], provider: str) -> QueryPlanner:
    """Create a QueryPlanner instance with standard configuration."""
    return QueryPlanner(
        llm_model=config.get('llm', {}).get('decomposition_model', 'gpt-4'),
        provider=provider,
        config=config
    )


def _create_per_subq_retriever(vector_store: VectorStore, k: int = 5) -> PerSubQuestionRetriever:
    """Create a PerSubQuestionRetriever with standard configuration."""
    base_retriever = BaseRetriever(vector_store, k=k)
    return PerSubQuestionRetriever(base_retriever)


def _serialize_execution_trace(execution_trace: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert execution_trace to JSON-serializable format."""
    serialized = []
    for step in execution_trace:
        step_dict = {
            'sub_question': step.get('sub_question'),
            'dimension': step.get('dimension'),
            'answer': step.get('answer'),
            'order': step.get('order')
        }
        # Convert Document objects in sources to dicts
        if 'sources' in step and step['sources']:
            sources = step['sources']
            if isinstance(sources, list):
                step_dict['sources'] = [
                    _convert_document_to_dict(doc) if isinstance(doc, Document) else doc
                    for doc in sources
                ]
            else:
                step_dict['sources'] = sources
        serialized.append(step_dict)
    return serialized


def _run_executable_decomposition(
    question: str,
    vector_store: VectorStore,
    config: Dict[str, Any],
    provider: str,
    use_state_passing: bool
) -> Dict[str, Any]:
    """Run executable decomposition (B2 or B2-NoState).
    
    Args:
        question: The question to answer
        vector_store: Vector store instance
        config: Configuration dict
        provider: LLM provider
        use_state_passing: If True, uses B2 (with state). If False, uses B2-NoState.
    
    Returns:
        Dict with answer, citations, sub_questions, execution_trace
    """
    # Decompose query
    planner = _create_query_planner(config, provider)
    sub_questions = planner.decompose(question)
    
    # Create retriever and generator
    per_subq_retriever = _create_per_subq_retriever(vector_store)
    generator = ExecutableDecompositionGenerator(
        retriever=per_subq_retriever,
        use_state_passing=use_state_passing,
        provider=provider,
        config=config
    )
    
    # Convert sub-questions to dict format
    sub_q_dicts = _convert_sub_questions_to_dicts(sub_questions)
    
    # Generate answer
    result = generator.generate(question, sub_q_dicts)
    
    # Serialize execution_trace to make it JSON-serializable
    execution_trace = result.get('execution_trace', [])
    if execution_trace:
        execution_trace = _serialize_execution_trace(execution_trace)
    
    return {
        "answer": result['answer'],
        "citations": result.get('citations', []),
        "sub_questions": [sq.sub_question for sq in sub_questions],
        "execution_trace": execution_trace
    }


def load_config() -> Dict[str, Any]:
    """Load configuration from config.yaml."""
    config_path = Path(__file__).parent.parent.parent.parent / "config.yaml"
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


def process_pdf(pdf_path: str, chat_id: str) -> tuple[VectorStore, str, str]:
    """
    Process PDF and create vector store.
    
    Returns:
        tuple: (vector_store, paper_id, collection_name)
    """
    config = load_config()
    
    # Extract PDF
    extractor = PDFExtractor(
        min_text_length=config.get('pdf_extraction', {}).get('min_text_length', 100),
        min_text_density=config.get('pdf_extraction', {}).get('min_text_density', 0.5),
        extract_sections=config.get('pdf_extraction', {}).get('extract_sections', True)
    )
    
    pdf_data = extractor.extract_with_metadata(pdf_path)
    
    # Chunk text
    chunker = TokenizerChunker(
        chunk_size=config.get('chunking', {}).get('chunk_size', 512),
        chunk_overlap=config.get('chunking', {}).get('chunk_overlap', 100),
        encoding_name=config.get('chunking', {}).get('encoding_name', 'cl100k_base')
    )
    
    chunks = chunker.chunk_pages(pdf_data['pages'], pdf_data['paper_id'])
    
    # Create unique collection per chat
    collection_name = f"chat_{chat_id}"
    
    # Create vector store
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db",
        collection_name=collection_name,
        embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=False
    )
    
    vector_store.create_collection()
    vector_store.add_chunks(chunks)
    
    return vector_store, pdf_data['paper_id'], collection_name


def load_vector_store(collection_name: str) -> VectorStore:
    """Load existing vector store from ChromaDB collection."""
    print(f"Loading vector store with collection_name: '{collection_name}' (type: {type(collection_name)})")
    
    config = load_config()
    
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db",
        collection_name=collection_name,
        embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=False
    )
    
    # Load existing collection
    from langchain_chroma import Chroma
    print(f"Creating Chroma client with collection_name: '{collection_name}'")
    vector_store.vectorstore = Chroma(
        client=vector_store.client,
        collection_name=collection_name,
        embedding_function=vector_store.embeddings,
        persist_directory=vector_store.persist_directory
    )
    
    return vector_store


def generate_answer(
    question: str,
    collection_name: str,
    method: str = "B0 - Standard RAG",
    provider: str = "openai"
) -> Dict[str, Any]:
    """
    Generate answer using RAG.
    
    Args:
        question: The question to answer
        collection_name: ChromaDB collection name
        method: RAG method to use (B0, B1, B2, B2-NoState)
        provider: LLM provider (openai or ollama)
    
    Returns:
        dict: Result with answer, citations, etc.
    """
    config = load_config()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Load vector store
    vector_store = load_vector_store(collection_name)
    
    # B0 - Standard RAG
    if "B0" in method:
        retriever = BaseRetriever(vector_store, k=5)
        generator = BaselineGenerator(
            retriever.retriever,
            llm_model=config.get('llm', {}).get('generation_model', 'gpt-4'),
            provider=provider,
            config=config
        )
        result = generator.generate(question)
        
        return {
            "answer": result['answer'],
            "citations": result.get('citations', []),
            "method": method,
            "timestamp": timestamp
        }
    
    # B1 - Parallel Decomposition
    elif "B1" in method:
        # Decompose query
        planner = _create_query_planner(config, provider)
        sub_questions = planner.decompose(question)
        
        # Generate answer
        per_subq_retriever = _create_per_subq_retriever(vector_store)
        generator = ProvenanceAwareGenerator(
            per_subq_retriever,
            llm_model=config.get('llm', {}).get('generation_model', 'gpt-4'),
            provider=provider,
            config=config
        )
        
        sub_q_dicts = _convert_sub_questions_to_dicts(sub_questions)
        
        result = generator.generate_structured(question, sub_q_dicts)
        
        # Extract dimension answers (sub-question answers)
        dimension_answers = result.get('dimensions', {})
        print(f"DEBUG: dimension_answers keys: {list(dimension_answers.keys()) if dimension_answers else 'None'}")
        print(f"DEBUG: sub_questions dimensions: {[sq.dimension for sq in sub_questions]}")
        print(f"DEBUG: Full result keys: {list(result.keys())}")
        
        sub_question_details = []
        
        # Create a normalized lookup for dimension matching (handle case/whitespace)
        normalized_dimensions = {dim.strip(): dim for dim in dimension_answers.keys()}
        
        for sq in sub_questions:
            dimension = sq.dimension
            sub_q_text = sq.sub_question
            
            # Try exact match first
            dim_data = dimension_answers.get(dimension)
            
            # If no exact match, try normalized match
            if not dim_data:
                normalized_key = dimension.strip()
                if normalized_key in normalized_dimensions:
                    actual_key = normalized_dimensions[normalized_key]
                    dim_data = dimension_answers.get(actual_key)
                    print(f"DEBUG: Found dimension via normalization: '{dimension}' -> '{actual_key}'")
            
            if dim_data:
                answer_text = dim_data.get('answer', '')
                sources_list = dim_data.get('sources', [])
                sources_count = len(sources_list) if isinstance(sources_list, list) else 0
                print(f"DEBUG: Found answer for {dimension}: {len(answer_text)} chars, {sources_count} sources")
                sub_question_details.append({
                    "dimension": dimension,
                    "sub_question": sub_q_text,
                    "answer": answer_text,
                    "structured": dim_data.get('structured', []),
                    "sources": sources_count
                })
            else:
                print(f"DEBUG: No answer found for dimension: '{dimension}' (available: {list(dimension_answers.keys())})")
                sub_question_details.append({
                    "dimension": dimension,
                    "sub_question": sub_q_text,
                    "answer": "Not stated in paper",
                    "structured": [],
                    "sources": 0
                })
        
        print(f"DEBUG: Created {len(sub_question_details)} sub_question_details")
        if sub_question_details:
            print(f"DEBUG: First detail has answer length: {len(sub_question_details[0].get('answer', ''))}")
        
        return {
            "answer": result['answer'],
            "citations": result.get('citations', []),
            "sub_questions": [sq.sub_question for sq in sub_questions],
            "sub_question_details": sub_question_details,  # New: detailed sub-question answers
            "method": method,
            "timestamp": timestamp
        }
    
    # B2 - Executable Decomposition (with state)
    elif "B2 -" in method and "NoState" not in method:
        result = _run_executable_decomposition(
            question, vector_store, config, provider, use_state_passing=True
        )
        return {
            **result,
            "method": method,
            "timestamp": timestamp
        }
    
    # B2-NoState - Sequential (no state)
    elif "B2-NoState" in method:
        result = _run_executable_decomposition(
            question, vector_store, config, provider, use_state_passing=False
        )
        return {
            **result,
            "method": method,
            "timestamp": timestamp
        }
    
    else:
        # Unknown method
        return {
            "answer": f"Unknown method: {method}. Available methods: B0, B1, B2, B2-NoState",
            "citations": [],
            "method": method,
            "timestamp": timestamp
        }

