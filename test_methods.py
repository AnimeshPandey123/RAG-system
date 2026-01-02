"""Test script to verify all 4 RAG methods work correctly."""

import os
import sys
from pathlib import Path
import yaml

# Fix tokenizers parallelism warning
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.chunking import TokenizerChunker
from src.retrieval.vector_store import VectorStore
from src.retrieval.retriever import BaseRetriever, PerSubQuestionRetriever
from src.generation.synthesizer import BaselineGenerator, ProvenanceAwareGenerator
from src.generation.executor import ExecutableDecompositionGenerator
from src.decomposition.planner import QueryPlanner


def load_config():
    """Load configuration."""
    with open("config.yaml", 'r') as f:
        return yaml.safe_load(f)


def process_pdf(pdf_path: str, config: dict):
    """Process PDF and create vector store."""
    print(f"📄 Processing PDF: {pdf_path}")
    
    # Extract PDF
    extractor = PDFExtractor(
        min_text_length=config['pdf_extraction']['min_text_length'],
        min_text_density=config['pdf_extraction']['min_text_density'],
        extract_sections=config['pdf_extraction']['extract_sections']
    )
    pdf_data = extractor.extract_with_metadata(pdf_path)
    print(f"   Extracted {pdf_data['total_pages']} pages")
    
    # Chunk text
    chunker = TokenizerChunker(
        chunk_size=config['chunking']['chunk_size'],
        chunk_overlap=config['chunking']['chunk_overlap'],
        encoding_name=config['chunking']['encoding_name']
    )
    chunks = chunker.chunk_pages(pdf_data['pages'], pdf_data['paper_id'])
    print(f"   Created {len(chunks)} chunks")
    
    # Create vector store
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db",
        collection_name="test_papers",
        embedding_model=config['embeddings']['model'],
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=True
    )
    vector_store.create_collection()
    vector_store.add_chunks(chunks)
    print("   ✅ Vector store created\n")
    
    return vector_store, pdf_data['paper_id']


def test_b0(vector_store, question, config):
    """Test B0 - Standard RAG."""
    print("=" * 80)
    print("🔍 Testing B0 - Standard RAG")
    print("=" * 80)
    
    retriever = BaseRetriever(vector_store, k=5)
    generator = BaselineGenerator(
        retriever.retriever,
        llm_model=config['llm']['generation_model'],
        provider=config['llm']['provider'],
        config=config
    )
    
    result = generator.generate(question)
    
    print(f"Question: {question}\n")
    print(f"Answer:\n{result['answer']}\n")
    print(f"Citations: {len(result['citations'])} found")
    print()


def test_b1(vector_store, question, config):
    """Test B1 - Parallel Decomposition."""
    print("=" * 80)
    print("🔍 Testing B1 - Parallel Decomposition")
    print("=" * 80)
    
    # Decompose
    planner = QueryPlanner(
        llm_model=config['llm']['decomposition_model'],
        provider=config['llm']['provider'],
        config=config
    )
    sub_questions = planner.decompose(question)
    
    print(f"Question: {question}\n")
    print("Sub-questions:")
    for i, sq in enumerate(sub_questions, 1):
        print(f"  {i}. [{sq.dimension}] {sq.sub_question}")
    print()
    
    # Generate
    base_retriever = BaseRetriever(vector_store, k=5)
    per_subq_retriever = PerSubQuestionRetriever(base_retriever)
    generator = ProvenanceAwareGenerator(
        per_subq_retriever,
        llm_model=config['llm']['generation_model'],
        provider=config['llm']['provider'],
        config=config
    )
    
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
    
    result = generator.generate_structured(question, sub_q_dicts)
    
    print(f"Answer:\n{result['answer']}\n")
    print()


def test_b2(vector_store, question, config, use_state_passing=True):
    """Test B2 or B2-NoState."""
    method_name = "B2 - Executable Decomposition" if use_state_passing else "B2-NoState - Sequential (No State)"
    print("=" * 80)
    print(f"🔍 Testing {method_name}")
    print("=" * 80)
    
    # Decompose
    planner = QueryPlanner(
        llm_model=config['llm']['decomposition_model'],
        provider=config['llm']['provider'],
        config=config
    )
    sub_questions = planner.decompose(question)
    
    print(f"Question: {question}\n")
    print("Execution Plan:")
    for i, sq in enumerate(sub_questions, 1):
        print(f"  Step {i}: [{sq.dimension}] {sq.sub_question}")
    print()
    
    # Execute
    base_retriever = BaseRetriever(vector_store, k=5)
    per_subq_retriever = PerSubQuestionRetriever(base_retriever)
    executor = ExecutableDecompositionGenerator(
        per_subq_retriever,
        llm_model=config['llm']['generation_model'],
        temperature=config['llm']['temperature'],
        use_state_passing=use_state_passing,
        provider=config['llm']['provider'],
        config=config
    )
    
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
    
    result = executor.generate(question, sub_q_dicts)
    
    print("Execution Trace:")
    for i, step in enumerate(result['execution_trace'], 1):
        print(f"  Step {i}: {step['sub_question']}")
        print(f"  → {step['answer'][:100]}...")
        print()
    
    print(f"Final Answer:\n{result['answer']}\n")
    print(f"Metadata: {result['metadata']}")
    print()


def main():
    """Main test function."""
    print("\n" + "=" * 80)
    print("🧪 Testing All RAG Methods")
    print("=" * 80 + "\n")
    
    # Load config
    config = load_config()
    
    # Test PDF (use one from data/papers)
    pdf_path = "data/papers/lewis2020.pdf"
    
    # Test question
    question = "What are the main contributions of this paper and what are its limitations?"
    
    # Process PDF
    vector_store, paper_id = process_pdf(pdf_path, config)
    
    print(f"📋 Test Question: {question}\n")
    print(f"📄 Paper ID: {paper_id}\n")
    
    # Test all methods
    try:
        test_b0(vector_store, question, config)
    except Exception as e:
        print(f"❌ B0 failed: {e}\n")
    
    try:
        test_b1(vector_store, question, config)
    except Exception as e:
        print(f"❌ B1 failed: {e}\n")
    
    try:
        test_b2(vector_store, question, config, use_state_passing=True)
    except Exception as e:
        print(f"❌ B2 failed: {e}\n")
    
    try:
        test_b2(vector_store, question, config, use_state_passing=False)
    except Exception as e:
        print(f"❌ B2-NoState failed: {e}\n")
    
    print("=" * 80)
    print("✅ All tests completed!")
    print("=" * 80)


if __name__ == "__main__":
    main()

