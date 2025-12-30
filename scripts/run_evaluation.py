"""Reproducible evaluation script with 4 baselines.

Implements:
- B0: Standard RAG
- B1: Parallel Decomposition (current system)
- B2: Executable Decomposition (MVP)
- B2-NoState: Sequential without state (ablation)
"""

import sys
import os
import json
from pathlib import Path
from typing import Dict, List, Optional
import yaml
from datetime import datetime

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, assume env vars are set manually

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.chunking import TokenizerChunker
from src.retrieval.vector_store import VectorStore
from src.retrieval.retriever import BaseRetriever, PerSubQuestionRetriever
from src.generation.synthesizer import BaselineGenerator, ProvenanceAwareGenerator
from src.generation.executor import ExecutableDecompositionGenerator
from src.decomposition.planner import QueryPlanner


def load_config() -> Dict:
    """Load configuration from config.yaml."""
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


def setup_vector_store(pdf_path: str, config: Dict) -> tuple:
    """Setup vector store from PDF.
    
    Returns:
        (vector_store, paper_id)
    """
    print(f"Processing PDF: {pdf_path}")
    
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
    
    # Create vector store
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db_eval",
        collection_name=f"eval_{pdf_data['paper_id']}",
        embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=True
    )
    
    vector_store.create_collection()
    vector_store.add_chunks(chunks)
    
    print(f"  Indexed {len(chunks)} chunks")
    
    return vector_store, pdf_data['paper_id']


class BaselineEvaluator:
    """Evaluate all 4 baselines on question set."""
    
    def __init__(self, config: Dict):
        """Initialize evaluator with config."""
        self.config = config
        self.provider = config.get('llm', {}).get('provider', 'openai')
    
    def create_baseline_b0(self, vector_store: VectorStore) -> BaselineGenerator:
        """Create B0: Standard RAG baseline."""
        retriever = BaseRetriever(vector_store, k=5)
        generator = BaselineGenerator(
            retriever.retriever,
            llm_model=self.config.get('llm', {}).get('generation_model', 'gpt-4'),
            provider=self.provider,
            config=self.config
        )
        return generator
    
    def create_baseline_b1(self, vector_store: VectorStore) -> tuple:
        """Create B1: Parallel Decomposition baseline.
        
        Returns:
            (planner, generator)
        """
        planner = QueryPlanner(
            llm_model=self.config.get('llm', {}).get('decomposition_model', 'gpt-4'),
            provider=self.provider,
            config=self.config
        )
        
        base_retriever = BaseRetriever(vector_store, k=5)
        per_subq_retriever = PerSubQuestionRetriever(base_retriever)
        
        generator = ProvenanceAwareGenerator(
            per_subq_retriever,
            llm_model=self.config.get('llm', {}).get('generation_model', 'gpt-4'),
            provider=self.provider,
            config=self.config
        )
        
        return planner, generator
    
    def create_baseline_b2(
        self,
        vector_store: VectorStore,
        use_state_passing: bool = True
    ) -> tuple:
        """Create B2 (or B2-NoState): Executable Decomposition.
        
        Args:
            use_state_passing: If True, creates B2. If False, creates B2-NoState.
            
        Returns:
            (planner, generator)
        """
        planner = QueryPlanner(
            llm_model=self.config.get('llm', {}).get('decomposition_model', 'gpt-4'),
            provider=self.provider,
            config=self.config
        )
        
        base_retriever = BaseRetriever(vector_store, k=5)
        per_subq_retriever = PerSubQuestionRetriever(base_retriever)
        
        generator = ExecutableDecompositionGenerator(
            per_subq_retriever,
            llm_model=self.config.get('llm', {}).get('generation_model', 'gpt-4'),
            temperature=0.0,
            use_state_passing=use_state_passing,
            enable_retry=False,  # Disable retry for MVP
            provider=self.provider,
            config=self.config
        )
        
        return planner, generator
    
    def run_baseline_b0(
        self,
        generator: BaselineGenerator,
        question: Dict
    ) -> Dict:
        """Run B0: Standard RAG on question."""
        question_text = question['question']
        
        try:
            result = generator.generate(question_text)
            return {
                'answer': result['answer'],
                'sources': [
                    {
                        'page': doc.metadata.get('page'),
                        'section': doc.metadata.get('section'),
                        'chunk_id': doc.metadata.get('chunk_id')
                    }
                    for doc in result['sources']
                ],
                'citations': result.get('citations', []),
                'system': 'B0',
                'error': None
            }
        except Exception as e:
            return {
                'answer': '',
                'sources': [],
                'citations': [],
                'system': 'B0',
                'error': str(e)
            }
    
    def run_baseline_b1(
        self,
        planner: QueryPlanner,
        generator: ProvenanceAwareGenerator,
        question: Dict
    ) -> Dict:
        """Run B1: Parallel Decomposition on question."""
        question_text = question['question']
        
        try:
            # Decompose
            sub_questions = planner.decompose(question_text)
            
            # Convert to dict format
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
            
            # Generate (parallel)
            result = generator.generate_structured(question_text, sub_q_dicts)
            
            return {
                'answer': result['answer'],
                'sub_questions': sub_q_dicts,
                'dimensions': result.get('dimensions', {}),
                'sources': [
                    {
                        'page': doc.metadata.get('page'),
                        'section': doc.metadata.get('section'),
                        'chunk_id': doc.metadata.get('chunk_id')
                    }
                    for doc in result.get('sources', [])
                ],
                'system': 'B1',
                'error': None
            }
        except Exception as e:
            return {
                'answer': '',
                'sub_questions': [],
                'dimensions': {},
                'sources': [],
                'system': 'B1',
                'error': str(e)
            }
    
    def run_baseline_b2(
        self,
        planner: QueryPlanner,
        generator: ExecutableDecompositionGenerator,
        question: Dict,
        system_name: str = 'B2'
    ) -> Dict:
        """Run B2 (or B2-NoState): Executable Decomposition on question."""
        question_text = question['question']
        question_type = question.get('type', 'general')
        
        try:
            # Decompose
            sub_questions = planner.decompose(question_text)
            
            # Convert to dict format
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
            
            # Generate (sequential with or without state)
            result = generator.generate(question_text, sub_q_dicts, question_type)
            
            return {
                'answer': result['answer'],
                'sub_questions': sub_q_dicts,
                'execution_trace': [
                    {
                        'sub_question': step['sub_question'],
                        'dimension': step['dimension'],
                        'answer': step['answer'],
                        'order': step['order']
                    }
                    for step in result['execution_trace']
                ],
                'sources': [
                    {
                        'page': doc.metadata.get('page'),
                        'section': doc.metadata.get('section'),
                        'chunk_id': doc.metadata.get('chunk_id')
                    }
                    for doc in result.get('sources', [])
                ],
                'metadata': result.get('metadata', {}),
                'system': system_name,
                'error': None
            }
        except Exception as e:
            return {
                'answer': '',
                'sub_questions': [],
                'execution_trace': [],
                'sources': [],
                'metadata': {},
                'system': system_name,
                'error': str(e)
            }
    
    def evaluate_question(
        self,
        question: Dict,
        vector_store: VectorStore
    ) -> Dict:
        """Evaluate all 4 baselines on single question."""
        question_id = question['question_id']
        print(f"\n  Question {question_id}: {question['question'][:80]}...")
        
        results = {}
        
        # B0: Standard RAG
        print("    Running B0 (Standard RAG)...")
        b0_generator = self.create_baseline_b0(vector_store)
        results['B0'] = self.run_baseline_b0(b0_generator, question)
        
        # B1: Parallel Decomposition
        print("    Running B1 (Parallel Decomposition)...")
        b1_planner, b1_generator = self.create_baseline_b1(vector_store)
        results['B1'] = self.run_baseline_b1(b1_planner, b1_generator, question)
        
        # B2: Executable Decomposition
        print("    Running B2 (Executable Decomposition)...")
        b2_planner, b2_generator = self.create_baseline_b2(vector_store, use_state_passing=True)
        results['B2'] = self.run_baseline_b2(b2_planner, b2_generator, question, 'B2')
        
        # B2-NoState: Sequential without state
        print("    Running B2-NoState (Sequential without state)...")
        b2ns_planner, b2ns_generator = self.create_baseline_b2(vector_store, use_state_passing=False)
        results['B2-NoState'] = self.run_baseline_b2(b2ns_planner, b2ns_generator, question, 'B2-NoState')
        
        return results
    
    def evaluate_dataset(
        self,
        questions: List[Dict],
        vector_stores: Dict[str, VectorStore]
    ) -> List[Dict]:
        """Evaluate all questions across all baselines.
        
        Args:
            questions: List of question dicts
            vector_stores: Dict mapping paper_id to VectorStore
            
        Returns:
            List of evaluation results
        """
        results = []
        
        for i, question in enumerate(questions, 1):
            print(f"\nEvaluating question {i}/{len(questions)}")
            
            paper_id = question.get('paper_id')
            if paper_id not in vector_stores:
                print(f"  ERROR: Paper {paper_id} not in vector stores. Skipping.")
                continue
            
            vector_store = vector_stores[paper_id]
            
            question_results = self.evaluate_question(question, vector_store)
            
            results.append({
                'question_id': question['question_id'],
                'question': question['question'],
                'type': question.get('type', 'general'),
                'paper_id': paper_id,
                'baselines': question_results
            })
        
        return results


def main():
    """Main evaluation entry point."""
    print("=" * 80)
    print("Executable Decomposition RAG - Evaluation")
    print("=" * 80)
    
    # Load config
    config = load_config()
    print(f"\nLoaded config (provider: {config.get('llm', {}).get('provider', 'openai')})")
    
    # Load questions
    questions_path = Path(__file__).parent.parent / "data" / "evaluation" / "questions.json"
    if not questions_path.exists():
        print(f"\nERROR: Questions file not found: {questions_path}")
        print("Please create data/evaluation/questions.json first.")
        return
    
    with open(questions_path, 'r') as f:
        questions_data = json.load(f)
    
    questions = questions_data.get('questions', [])
    print(f"\nLoaded {len(questions)} questions")
    
    # Get unique paper IDs
    paper_ids = list(set(q.get('paper_id') for q in questions))
    print(f"Papers to index: {paper_ids}")
    
    # Setup vector stores for each paper
    print("\n" + "=" * 80)
    print("Setting up vector stores...")
    print("=" * 80)
    
    vector_stores = {}
    papers_dir = Path(__file__).parent.parent / "data" / "papers"
    
    for paper_id in paper_ids:
        # Find PDF file
        pdf_path = papers_dir / f"{paper_id}.pdf"
        if not pdf_path.exists():
            # Try alternative naming
            pdf_path = papers_dir / "paper.pdf"  # Default name
            if not pdf_path.exists():
                print(f"\nWARNING: PDF not found for {paper_id}, skipping")
                continue
        
        vector_store, indexed_paper_id = setup_vector_store(str(pdf_path), config)
        vector_stores[paper_id] = vector_store
    
    if not vector_stores:
        print("\nERROR: No vector stores created. Check PDF files in data/papers/")
        return
    
    # Run evaluation
    print("\n" + "=" * 80)
    print("Running evaluation...")
    print("=" * 80)
    
    evaluator = BaselineEvaluator(config)
    results = evaluator.evaluate_dataset(questions, vector_stores)
    
    # Save results
    output_dir = Path(__file__).parent.parent / "data" / "evaluation" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"evaluation_results_{timestamp}.json"
    
    with open(output_path, 'w') as f:
        json.dump({
            'timestamp': timestamp,
            'config': {
                'provider': config.get('llm', {}).get('provider'),
                'generation_model': config.get('llm', {}).get('generation_model'),
                'decomposition_model': config.get('llm', {}).get('decomposition_model')
            },
            'questions': len(questions),
            'results': results
        }, f, indent=2, default=str)
    
    print(f"\n" + "=" * 80)
    print(f"Results saved to: {output_path}")
    print("=" * 80)
    
    # Print summary
    print("\nSummary:")
    print(f"  Total questions: {len(results)}")
    print(f"  Successful: {sum(1 for r in results if all(b.get('error') is None for b in r['baselines'].values()))}")
    print(f"  Errors: {sum(1 for r in results if any(b.get('error') is not None for b in r['baselines'].values()))}")
    
    print("\nNext steps:")
    print("1. Review results in:", output_path)
    print("2. Perform manual scoring using docs/EVALUATION_RUBRIC.md")
    print("3. Run: python scripts/compute_metrics.py", output_path.name)


if __name__ == "__main__":
    main()
