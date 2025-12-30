"""Test a single question through all 4 baselines.

Usage:
    python test_single_question.py --question-id L1
    python test_single_question.py --question-id T4
    python test_single_question.py  # Uses first question by default
"""

import sys
import json
import argparse
from pathlib import Path
from pprint import pprint

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, assume env vars are set manually

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from scripts.run_evaluation import (
    load_config,
    setup_vector_store,
    BaselineEvaluator
)


def load_question(question_id: str = None):
    """Load a specific question or first question if none specified."""
    questions_path = Path(__file__).parent / "data" / "evaluation" / "questions_template.json"
    
    if not questions_path.exists():
        questions_path = Path(__file__).parent / "data" / "evaluation" / "questions.json"
    
    if not questions_path.exists():
        print("ERROR: No questions file found!")
        print("Looking for: questions_template.json or questions.json")
        return None
    
    with open(questions_path, 'r') as f:
        data = json.load(f)
    
    questions = data.get('questions', [])
    
    if not questions:
        print("ERROR: No questions found in file!")
        return None
    
    if question_id:
        # Find specific question
        for q in questions:
            if q.get('question_id') == question_id:
                return q
        print(f"ERROR: Question ID '{question_id}' not found!")
        print(f"Available IDs: {[q.get('question_id') for q in questions]}")
        return None
    else:
        # Return first question
        return questions[0]


def find_pdf_for_paper(paper_id: str) -> Path:
    """Find PDF file for given paper_id."""
    papers_dir = Path(__file__).parent / "data" / "papers"
    
    # Try exact match
    pdf_path = papers_dir / f"{paper_id}.pdf"
    if pdf_path.exists():
        return pdf_path
    
    # Try alternatives
    alternatives = {
        'lewis2020': 'paper.pdf',
        'tan2023': 'paper_n2.pdf',
        'paper': 'paper.pdf',
        'paper_n2': 'paper_n2.pdf'
    }
    
    if paper_id in alternatives:
        pdf_path = papers_dir / alternatives[paper_id]
        if pdf_path.exists():
            return pdf_path
    
    # List available PDFs
    available = list(papers_dir.glob("*.pdf"))
    if available:
        print(f"\nWARNING: PDF not found for '{paper_id}'")
        print(f"Available PDFs: {[p.name for p in available]}")
        # Return first PDF as fallback
        return available[0]
    
    return None


def print_result(baseline_name: str, result: dict):
    """Pretty print result from a baseline."""
    print(f"\n{'=' * 80}")
    print(f"  {baseline_name}")
    print(f"{'=' * 80}")
    
    if result.get('error'):
        print(f"❌ ERROR: {result['error']}")
        return
    
    print(f"\n📝 ANSWER:\n{result['answer']}\n")
    
    if 'sub_questions' in result and result['sub_questions']:
        print(f"🔍 SUB-QUESTIONS ({len(result['sub_questions'])}):")
        for i, sq in enumerate(result['sub_questions'], 1):
            print(f"  {i}. [{sq.get('dimension', 'N/A')}] {sq.get('sub_question', 'N/A')}")
        print()
    
    if 'execution_trace' in result and result['execution_trace']:
        print(f"🔄 EXECUTION TRACE:")
        for i, step in enumerate(result['execution_trace'], 1):
            print(f"\n  Step {i} [{step.get('dimension', 'N/A')}]:")
            print(f"    Q: {step.get('sub_question', 'N/A')[:100]}...")
            print(f"    A: {step.get('answer', 'N/A')[:100]}...")
        print()
    
    if 'sources' in result and result['sources']:
        print(f"📚 SOURCES ({len(result['sources'])}):")
        pages = set()
        for src in result['sources']:
            if src.get('page'):
                pages.add(src['page'])
        print(f"  Pages: {sorted(pages)}")
    
    if 'citations' in result and result['citations']:
        print(f"  Citations: {result['citations']}")
    
    print()


def main():
    parser = argparse.ArgumentParser(description='Test a single question through all 4 baselines')
    parser.add_argument('--question-id', '-q', type=str, help='Question ID to test (e.g., L1, T4)')
    parser.add_argument('--baseline', '-b', type=str, 
                       choices=['B0', 'B1', 'B2', 'B2-NoState', 'all'],
                       default='all',
                       help='Run specific baseline only (default: all)')
    args = parser.parse_args()
    
    print("=" * 80)
    print("SINGLE QUESTION TEST")
    print("=" * 80)
    
    # Load config
    config = load_config()
    print(f"\n✓ Config loaded (provider: {config.get('llm', {}).get('provider', 'openai')})")
    
    # Load question
    question = load_question(args.question_id)
    if not question:
        return
    
    print(f"\n✓ Question loaded: {question['question_id']}")
    print(f"\n📋 QUESTION ({question.get('type', 'N/A')}):")
    print(f"   {question['question']}")
    print(f"\n📄 Paper: {question.get('paper_id', 'N/A')}")
    
    # Find PDF
    pdf_path = find_pdf_for_paper(question.get('paper_id'))
    if not pdf_path:
        print("\n❌ ERROR: No PDF found!")
        return
    
    print(f"\n✓ PDF found: {pdf_path.name}")
    
    # Setup vector store
    print(f"\n⏳ Setting up vector store...")
    vector_store, indexed_paper_id = setup_vector_store(str(pdf_path), config)
    print(f"✓ Vector store ready ({indexed_paper_id})")
    
    # Create evaluator
    evaluator = BaselineEvaluator(config)
    
    # Run baselines
    print("\n" + "=" * 80)
    print("RUNNING BASELINES")
    print("=" * 80)
    
    baselines_to_run = ['B0', 'B1', 'B2', 'B2-NoState'] if args.baseline == 'all' else [args.baseline]
    
    for baseline in baselines_to_run:
        print(f"\n⏳ Running {baseline}...")
        
        try:
            if baseline == 'B0':
                generator = evaluator.create_baseline_b0(vector_store)
                result = evaluator.run_baseline_b0(generator, question)
            elif baseline == 'B1':
                planner, generator = evaluator.create_baseline_b1(vector_store)
                result = evaluator.run_baseline_b1(planner, generator, question)
            elif baseline == 'B2':
                planner, generator = evaluator.create_baseline_b2(vector_store, use_state_passing=True)
                result = evaluator.run_baseline_b2(planner, generator, question, 'B2')
            elif baseline == 'B2-NoState':
                planner, generator = evaluator.create_baseline_b2(vector_store, use_state_passing=False)
                result = evaluator.run_baseline_b2(planner, generator, question, 'B2-NoState')
            
            print_result(baseline, result)
            
        except Exception as e:
            print(f"❌ ERROR in {baseline}: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print("=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)
    print("\n💡 TIP: Compare the answers above to assess:")
    print("  • Completeness: Does the answer fully address the question?")
    print("  • Citations: Are sources properly referenced?")
    print("  • Sequential reasoning: Does B2 build on previous sub-answers?")
    print("  • Compositionality: Do B1's sub-answers fail to synthesize properly?")


if __name__ == "__main__":
    main()

