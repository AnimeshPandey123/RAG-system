"""CLI demo for RAG + Query Decomposition Academic QA System."""

import os
import sys
import argparse
import yaml
import requests
from pathlib import Path

# Fix tokenizers parallelism warning
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

# Load .env file if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, try to load .env manually
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip())

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.chunking import TokenizerChunker
from src.retrieval.vector_store import VectorStore
from src.retrieval.retriever import BaseRetriever
from src.generation.synthesizer import BaselineGenerator
from src.decomposition.planner import QueryPlanner
from src.generation.synthesizer import ProvenanceAwareGenerator
from src.retrieval.retriever import PerSubQuestionRetriever
from src.utils.llm_factory import create_llm_from_config


def load_config(config_path: str = "config.yaml"):
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def process_pdf(pdf_path: str, config: dict):
    """Process PDF and create vector store."""
    print(f"Processing PDF: {pdf_path}")
    
    # Extract PDF
    extractor = PDFExtractor(
        min_text_length=config['pdf_extraction']['min_text_length'],
        min_text_density=config['pdf_extraction']['min_text_density'],
        extract_sections=config['pdf_extraction']['extract_sections']
    )
    
    pdf_data = extractor.extract_with_metadata(pdf_path)
    print(f"Extracted {pdf_data['total_pages']} pages ({pdf_data['valid_pages']} valid)")
    
    # Chunk text
    print("Chunking text...", flush=True)
    chunker = TokenizerChunker(
        chunk_size=config['chunking']['chunk_size'],
        chunk_overlap=config['chunking']['chunk_overlap'],
        encoding_name=config['chunking']['encoding_name']
    )
    
    chunks = chunker.chunk_pages(pdf_data['pages'], pdf_data['paper_id'])
    print(f"Created {len(chunks)} chunks")
    
    if len(chunks) > 100:
        print(f"Note: Large number of chunks ({len(chunks)}). Embedding may take a while...")
    
    # Create vector store
    print("Creating vector store...")
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    print(f"Embedding provider: {embedding_provider}, model: {config['embeddings']['model']}")
    
    vector_store = VectorStore(
        persist_directory=config['vector_store']['persist_directory'],
        collection_name=config['vector_store']['collection_name'],
        embedding_model=config['embeddings']['model'],
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=config['vector_store'].get('auto_clear', True)
    )
    
    vector_store.create_collection()
    print(f"Adding {len(chunks)} chunks to vector store (this may take a while for large documents)...")
    vector_store.add_chunks(chunks)
    print("✓ Vector store created and populated")
    
    return vector_store, pdf_data['paper_id']


def baseline_qa(vector_store: VectorStore, question: str, config: dict):
    """Run baseline RAG QA."""
    print(f"\n=== Baseline RAG ===")
    print(f"Question: {question}\n")
    
    # Create retriever
    retriever = BaseRetriever(
        vector_store,
        k=config['retrieval']['top_k']
    )
    
    # Create generator
    generator = BaselineGenerator(
        retriever.retriever,
        llm_model=config.get('llm', {}).get('generation_model', 'gpt-4'),
        temperature=config.get('llm', {}).get('temperature', 0.0),
        provider=config.get('llm', {}).get('provider', 'openai'),
        config=config
    )
    
    # Generate answer
    result = generator.generate(question)
    
    print("Answer:")
    print(result['answer'])
    print("\nCitations:")
    for citation in result['citations']:
        print(f"  - {citation['text']} (Page {citation['page']})")
    
    return result


def decomposed_qa(vector_store: VectorStore, question: str, config: dict):
    """Run decomposed RAG QA."""
    print(f"\n=== Decomposed RAG ===")
    print(f"Question: {question}\n")
    
    # Decompose query
    planner = QueryPlanner(
        llm_model=config.get('llm', {}).get('decomposition_model', 'gpt-4'),
        temperature=config.get('llm', {}).get('temperature', 0.0),
        use_fallback=config.get('decomposition', {}).get('use_fallback', True),
        provider=config.get('llm', {}).get('provider', 'openai'),
        config=config
    )
    
    sub_questions = planner.decompose(question)
    print(f"Decomposed into {len(sub_questions)} sub-questions:")
    for sq in sub_questions:
        print(f"  [{sq.dimension}] {sq.sub_question}")
    print()
    
    # Create retriever
    base_retriever = BaseRetriever(
        vector_store,
        k=config['retrieval']['top_k']
    )
    
    per_subq_retriever = PerSubQuestionRetriever(
        base_retriever,
        section_boosting=config['retrieval']['section_boosting']
    )
    
    # Create generator
    generator = ProvenanceAwareGenerator(
        per_subq_retriever,
        llm_model=config.get('llm', {}).get('generation_model', 'gpt-4'),
        temperature=config.get('llm', {}).get('temperature', 0.0),
        use_conflict_resolution=config.get('generation', {}).get('use_conflict_resolution', True),
        provider=config.get('llm', {}).get('provider', 'openai'),
        config=config
    )
    
    # Convert sub-questions to dict format
    sub_q_dicts = [
        {
            "dimension": sq.dimension,
            "sub_question": sq.sub_question,
            "expected_evidence_type": sq.expected_evidence_type,
            "stop_condition": sq.stop_condition,
            "order": sq.order
        }
        for sq in sub_questions
    ]
    
    # Generate answer
    result = generator.generate_structured(question, sub_q_dicts)
    
    print("Answer:")
    print(result['answer'])
    
    if 'conflict_notes' in result and result['conflict_notes']:
        print("\nConflict Notes:")
        for note in result['conflict_notes']:
            print(f"  - {note['note']}")
    
    return result


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="RAG + Query Decomposition for Academic Paper QA"
    )
    parser.add_argument(
        "pdf_path",
        type=str,
        help="Path to PDF file"
    )
    parser.add_argument(
        "question",
        type=str,
        help="Question to ask about the paper"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to config file (default: config.yaml)"
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["baseline", "decomposed", "both"],
        default="both",
        help="QA mode: baseline, decomposed, or both (default: both)"
    )
    parser.add_argument(
        "--skip-processing",
        action="store_true",
        help="Skip PDF processing (use existing vector store)"
    )
    
    args = parser.parse_args()
    
    # Load config
    if not os.path.exists(args.config):
        print(f"Config file not found: {args.config}")
        print("Using default configuration")
        config = load_config() if os.path.exists("config.yaml") else {}
    else:
        config = load_config(args.config)
    
    # Check provider configuration
    provider = config.get('llm', {}).get('provider', 'openai')
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    
    # Warn if OpenAI is selected but no API key
    if provider == 'openai' and not os.environ.get('OPENAI_API_KEY') and not config.get('llm', {}).get('api_key'):
        print("⚠ Warning: OpenAI provider selected but no API key found.")
        print("   Set OPENAI_API_KEY in .env file or config.yaml")
        print("   Switching to Ollama for this run...")
        config['llm']['provider'] = 'ollama'
        provider = 'ollama'
    
    # Check if OpenAI is needed for LLM or embeddings
    if provider == 'openai' or embedding_provider == 'openai':
        if 'llm' not in config or not config['llm'].get('api_key'):
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                print("Warning: OPENAI_API_KEY not set, but OpenAI is configured for LLM or embeddings")
                if provider == 'openai':
                    print("Error: OPENAI_API_KEY required when using OpenAI for LLM")
                    sys.exit(1)
                elif embedding_provider == 'openai':
                    print("Error: OPENAI_API_KEY required when using OpenAI for embeddings")
                    sys.exit(1)
            os.environ['OPENAI_API_KEY'] = api_key
    
    if provider == 'ollama':
        # Check if Ollama is running
        ollama_url = config.get('ollama', {}).get('base_url', 'http://localhost:11434')
        try:
            response = requests.get(f"{ollama_url}/api/tags", timeout=2)
            if response.status_code != 200:
                print(f"Warning: Ollama may not be running at {ollama_url}")
        except Exception:
            print(f"Warning: Could not connect to Ollama at {ollama_url}")
            print("Make sure Ollama is installed and running. See: https://ollama.ai")
    
    # Process PDF (unless skipping)
    if not args.skip_processing:
        vector_store, paper_id = process_pdf(args.pdf_path, config)
    else:
        # Load existing vector store
        embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
        ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
        
        vector_store = VectorStore(
            persist_directory=config.get('vector_store', {}).get('persist_directory', './chroma_db'),
            collection_name=config.get('vector_store', {}).get('collection_name', 'academic_papers'),
            embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
            embedding_provider=embedding_provider,
            ollama_base_url=ollama_base_url,
            auto_clear=False  # Don't auto-clear when skipping processing
        )
        vector_store.create_collection()
        print("Using existing vector store")
    
    # Run QA
    if args.mode in ["baseline", "both"]:
        baseline_qa(vector_store, args.question, config)
    
    if args.mode in ["decomposed", "both"]:
        decomposed_qa(vector_store, args.question, config)


if __name__ == "__main__":
    main()

