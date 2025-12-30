"""Generate a markdown scoring sheet for easy copy-paste scoring.

Creates a human-readable markdown file where you can review all answers
and fill in scores in a simple format.
"""

import json
import sys
from pathlib import Path
from typing import Dict


def truncate(text: str, max_len: int = 300) -> str:
    """Truncate text for readability."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "... [truncated]"


def generate_markdown(eval_results: Dict, gold_answers: Dict, output_path: Path):
    """Generate markdown scoring sheet."""
    
    md = []
    md.append("# Manual Scoring Sheet")
    md.append("")
    md.append(f"**Results file:** {eval_results.get('timestamp', 'N/A')}")
    md.append(f"**Total questions:** {len(eval_results.get('results', []))}")
    md.append(f"**Date:** 2025-12-30")
    md.append("")
    md.append("---")
    md.append("")
    md.append("## Scoring Guide")
    md.append("")
    md.append("**Completeness (0-2):**")
    md.append("- 0 = Incomplete or 'Not stated' when answer exists")
    md.append("- 1 = Partial (50-80% addressed)")
    md.append("- 2 = Complete")
    md.append("")
    md.append("**Correctness:**")
    md.append("- Correct = All claims accurate")
    md.append("- Partially Correct = Mix")
    md.append("- Incorrect = Wrong/hallucinated")
    md.append("")
    md.append("**Citation Coverage:**")
    md.append("- 0 = No citations")
    md.append("- 50 = Has citations but <2 sections (argumentative)")
    md.append("- 100 = Valid, ≥2 sections (argumentative)")
    md.append("")
    md.append("**Compositionality Failure (B1/B2/B2-NoState only):**")
    md.append("- true = Sub-questions scored ≥1 BUT final = 0")
    md.append("- false = Otherwise")
    md.append("")
    md.append("---")
    md.append("")
    
    # Process each question
    for i, question in enumerate(eval_results.get('results', []), 1):
        question_id = question['question_id']
        question_text = question['question']
        question_type = question['type']
        
        md.append(f"## Question {i}: {question_id} ({question_type})")
        md.append("")
        md.append(f"**Q:** {question_text}")
        md.append("")
        
        # Gold answer if available
        if question_id in gold_answers:
            gold = gold_answers[question_id]
            md.append(f"**GOLD ANSWER:** {gold.get('gold_answer', 'N/A')}")
            md.append("")
        
        md.append("---")
        md.append("")
        
        # Show each baseline answer
        baselines = ['B0', 'B1', 'B2', 'B2-NoState']
        for baseline in baselines:
            if baseline not in question['baselines']:
                continue
            
            answer_data = question['baselines'][baseline]
            
            md.append(f"### {baseline}")
            md.append("")
            md.append(f"**Answer:** {answer_data.get('answer', 'N/A')}")
            md.append("")
            
            if answer_data.get('sub_questions'):
                md.append(f"**Sub-questions ({len(answer_data['sub_questions'])}):**")
                for j, sq in enumerate(answer_data['sub_questions'], 1):
                    md.append(f"{j}. [{sq.get('dimension')}] {sq.get('sub_question')}")
                md.append("")
            
            if answer_data.get('execution_trace'):
                md.append(f"**Execution trace:** {len(answer_data['execution_trace'])} steps")
                md.append("")
            
            if answer_data.get('error'):
                md.append(f"**ERROR:** {answer_data['error']}")
                md.append("")
            
            # Scoring template
            md.append("**SCORE:**")
            md.append("```")
            md.append("Completeness: [0/1/2]")
            md.append("Correctness: [Correct/Partially Correct/Incorrect]")
            md.append("Citation Coverage: [0/50/100]")
            if baseline in ['B1', 'B2', 'B2-NoState']:
                md.append("Compositionality Failure: [true/false]")
                if answer_data.get('sub_questions'):
                    num_subs = len(answer_data['sub_questions'])
                    md.append(f"Sub-question scores: [{' '.join(['2'] * num_subs)}]  (space-separated)")
            md.append("Notes: ")
            md.append("```")
            md.append("")
        
        md.append("---")
        md.append("")
    
    # Write to file
    with open(output_path, 'w') as f:
        f.write('\n'.join(md))
    
    print(f"✓ Scoring sheet generated: {output_path}")
    print(f"\nNext steps:")
    print(f"1. Open {output_path.name} in your editor")
    print(f"2. Fill in the [bracketed] values with your scores")
    print(f"3. Run: python scripts/parse_scoring_sheet.py {output_path.name}")


def load_evaluation_results(results_path: Path) -> Dict:
    """Load evaluation results JSON."""
    with open(results_path, 'r') as f:
        return json.load(f)


def load_gold_answers(questions_path: Path) -> Dict:
    """Load questions JSON to get gold answers."""
    if questions_path.exists():
        with open(questions_path, 'r') as f:
            data = json.load(f)
            return {q['question_id']: q for q in data.get('questions', [])}
    return {}


def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Usage: python generate_scoring_sheet.py evaluation_results_TIMESTAMP.json")
        print("\nExample:")
        print("  python generate_scoring_sheet.py evaluation_results_20251230_192806.json")
        return
    
    results_filename = sys.argv[1]
    results_path = Path(__file__).parent.parent / "data" / "evaluation" / "results" / results_filename
    
    if not results_path.exists():
        print(f"ERROR: Results file not found: {results_path}")
        return
    
    # Load data
    print("Loading evaluation results...")
    eval_results = load_evaluation_results(results_path)
    
    # Load gold answers
    questions_path = Path(__file__).parent.parent / "data" / "evaluation" / "questions.json"
    gold_answers = load_gold_answers(questions_path)
    
    # Generate markdown
    timestamp = results_filename.replace('evaluation_results_', '').replace('.json', '')
    output_path = results_path.parent / f"scoring_sheet_{timestamp}.md"
    
    generate_markdown(eval_results, gold_answers, output_path)


if __name__ == "__main__":
    main()

