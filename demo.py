"""Streamlit demo for RAG + Query Decomposition Academic QA."""

import streamlit as st
import os
import sys
from pathlib import Path
import yaml
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Fix tokenizers parallelism warning
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.chunking import TokenizerChunker
from src.retrieval.vector_store import VectorStore
from src.retrieval.retriever import BaseRetriever, PerSubQuestionRetriever
from src.generation.synthesizer import BaselineGenerator, ProvenanceAwareGenerator
from src.decomposition.planner import QueryPlanner
import requests


def load_config():
    """Load configuration."""
    config_path = Path("config.yaml")
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


@st.cache_resource
def process_pdf(pdf_file, config):
    """Process PDF and create vector store (cached)."""
    # Save uploaded file temporarily
    temp_path = f"/tmp/{pdf_file.name}"
    with open(temp_path, "wb") as f:
        f.write(pdf_file.getbuffer())
    
    # Extract PDF
    extractor = PDFExtractor(
        min_text_length=config.get('pdf_extraction', {}).get('min_text_length', 100),
        min_text_density=config.get('pdf_extraction', {}).get('min_text_density', 0.5),
        extract_sections=config.get('pdf_extraction', {}).get('extract_sections', True)
    )
    
    pdf_data = extractor.extract_with_metadata(temp_path)
    
    # Chunk text
    chunker = TokenizerChunker(
        chunk_size=config.get('chunking', {}).get('chunk_size', 512),
        chunk_overlap=config.get('chunking', {}).get('chunk_overlap', 100),
        encoding_name=config.get('chunking', {}).get('encoding_name', 'cl100k_base')
    )
    
    chunks = chunker.chunk_pages(pdf_data['pages'], pdf_data['paper_id'])
    
    # Create vector store
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db",
        collection_name="academic_papers",
        embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=config.get('vector_store', {}).get('auto_clear', True)
    )
    
    vector_store.create_collection()
    vector_store.add_chunks(chunks)
    
    return vector_store, pdf_data['paper_id']


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="Academic Paper QA",
        page_icon="📄",
        layout="wide"
    )
    
    st.title("📄 RAG + Query Decomposition for Academic Paper QA")
    
    config = load_config()
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("Configuration")
        mode = st.selectbox(
            "QA Mode",
            ["Baseline RAG", "Decomposed RAG", "Both"]
        )
        
        # LLM Provider selection
        provider = st.selectbox(
            "LLM Provider",
            ["openai", "ollama"],
            index=0 if config.get('llm', {}).get('provider', 'openai') == 'openai' else 1
        )
        
        if provider == "ollama":
            ollama_url = st.text_input(
                "Ollama Base URL",
                value=config.get('ollama', {}).get('base_url', 'http://localhost:11434')
            )
            # Check Ollama connection
            try:
                response = requests.get(f"{ollama_url}/api/tags", timeout=2)
                if response.status_code == 200:
                    st.success("✓ Ollama connected")
                else:
                    st.warning("⚠ Ollama may not be running")
            except:
                st.error("✗ Cannot connect to Ollama")
        
        use_hybrid = st.checkbox("Use Hybrid Retrieval", value=False)
        use_reranking = st.checkbox("Use Reranking", value=False)
    
    # File upload
    st.header("Upload PDF")
    pdf_file = st.file_uploader("Choose a PDF file", type="pdf")
    
    if pdf_file is not None:
        with st.spinner("Processing PDF..."):
            try:
                vector_store, paper_id = process_pdf(pdf_file, config)
                st.success(f"PDF processed: {paper_id} ({len(vector_store.vectorstore.get()['ids'])} chunks)")
            except Exception as e:
                st.error(f"Error processing PDF: {e}")
                return
        
        # Question input
        st.header("Ask a Question")
        question = st.text_input("Enter your question about the paper:")
        
        if question:
            if "Baseline" in mode or "Both" in mode:
                with st.spinner("Generating answer (Baseline RAG)..."):
                    try:
                        retriever = BaseRetriever(vector_store, k=5)
                        generator = BaselineGenerator(
                            retriever.retriever,
                            llm_model=config.get('llm', {}).get('generation_model', 'gpt-4'),
                            provider=provider,
                            config={**config, 'llm': {**config.get('llm', {}), 'provider': provider}}
                        )
                        result = generator.generate(question)
                        
                        st.subheader("Baseline RAG Answer")
                        st.write(result['answer'])
                        
                        if result['citations']:
                            st.write("**Citations:**")
                            for citation in result['citations']:
                                st.write(f"- {citation['text']}")
                    except Exception as e:
                        st.error(f"Error: {e}")
            
            if "Decomposed" in mode or "Both" in mode:
                with st.spinner("Generating answer (Decomposed RAG)..."):
                    try:
                        # Decompose query
                        planner = QueryPlanner(
                            llm_model=config.get('llm', {}).get('decomposition_model', 'gpt-4'),
                            provider=provider,
                            config={**config, 'llm': {**config.get('llm', {}), 'provider': provider}}
                        )
                        sub_questions = planner.decompose(question)
                        
                        st.subheader("Query Decomposition")
                        for sq in sub_questions:
                            st.write(f"**[{sq.dimension}]** {sq.sub_question}")
                        
                        # Generate answer
                        base_retriever = BaseRetriever(vector_store, k=5)
                        per_subq_retriever = PerSubQuestionRetriever(base_retriever)
                        generator = ProvenanceAwareGenerator(
                            per_subq_retriever,
                            llm_model=config.get('llm', {}).get('generation_model', 'gpt-4'),
                            provider=provider,
                            config={**config, 'llm': {**config.get('llm', {}), 'provider': provider}}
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
                        
                        st.subheader("Decomposed RAG Answer")
                        st.write(result['answer'])
                    except Exception as e:
                        st.error(f"Error: {e}")


if __name__ == "__main__":
    main()

