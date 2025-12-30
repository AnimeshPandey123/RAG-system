"""Interactive scoring assistant for evaluation results.

Makes manual scoring easier by showing answers side-by-side and collecting scores interactively.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List
import os

# Color codes for terminal
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'


def clear_screen():
    """Clear terminal screen."""
    os.system('clear' if os.name != 'nt' else 'cls')


def print_header(text: str):
    """Print colored header."""
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'=' * 80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.HEADER}{text.center(80)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'=' * 80}{Colors.END}\n")


def print_section(title: str, content: str, color=Colors.CYAN):
    """Print a labeled section."""
    print(f"{Colors.BOLD}{color}{title}:{Colors.END}")
    print(f"{content}\n")


def truncate_text(text: str, max_length: int = 500) -> str:
    """Truncate long text for display."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + f"\n\n{Colors.YELLOW}[... truncated, full text in JSON ...]{Colors.END}"


def show_answer(baseline: str, answer_data: Dict, truncate: bool = True):
    """Display a single baseline answer."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'─' * 80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}  {baseline}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'─' * 80}{Colors.END}")
    
    answer = answer_data.get('answer', 'N/A')
    if truncate:
        answer = truncate_text(answer, 400)
    
    print(answer)
    
    # Show sub-questions if present
    if 'sub_questions' in answer_data and answer_data['sub_questions']:
        print(f"\n{Colors.CYAN}Sub-questions:{Colors.END}")
        for i, sq in enumerate(answer_data['sub_questions'], 1):
            print(f"  {i}. [{sq.get('dimension', 'N/A')}] {sq.get('sub_question', 'N/A')}")
    
    # Show execution trace summary if present
    if 'execution_trace' in answer_data and answer_data['execution_trace']:
        print(f"\n{Colors.CYAN}Execution steps: {len(answer_data['execution_trace'])}{Colors.END}")
    
    # Show error if present
    if answer_data.get('error'):
        print(f"\n{Colors.RED}ERROR: {answer_data['error']}{Colors.END}")
    
    print()


def get_completeness_score() -> int:
    """Get completeness score from user."""
    while True:
        print(f"{Colors.YELLOW}Completeness (0-2):{Colors.END}")
        print("  0 = Incomplete or 'Not stated' when info exists")
        print("  1 = Partial (50-80% of question addressed)")
        print("  2 = Complete (fully addresses question)")
        
        score = input(f"{Colors.GREEN}Enter score (0/1/2): {Colors.END}").strip()
        if score in ['0', '1', '2']:
            return int(score)
        print(f"{Colors.RED}Invalid input. Please enter 0, 1, or 2.{Colors.END}\n")


def get_correctness() -> str:
    """Get correctness category from user."""
    while True:
        print(f"\n{Colors.YELLOW}Correctness:{Colors.END}")
        print("  C = Correct (all claims accurate)")
        print("  P = Partially Correct (mix of correct/incorrect)")
        print("  I = Incorrect (wrong or hallucinated)")
        
        choice = input(f"{Colors.GREEN}Enter choice (C/P/I): {Colors.END}").strip().upper()
        if choice == 'C':
            return 'Correct'
        elif choice == 'P':
            return 'Partially Correct'
        elif choice == 'I':
            return 'Incorrect'
        print(f"{Colors.RED}Invalid input. Please enter C, P, or I.{Colors.END}\n")


def get_citation_coverage() -> int:
    """Get citation coverage score from user."""
    while True:
        print(f"\n{Colors.YELLOW}Citation Coverage:{Colors.END}")
        print("  0 = No citations")
        print("  50 = Has citations but <2 sections (for argumentative)")
        print("  100 = Valid citations, ≥2 sections (for argumentative)")
        
        score = input(f"{Colors.GREEN}Enter score (0/50/100): {Colors.END}").strip()
        if score in ['0', '50', '100']:
            return int(score)
        print(f"{Colors.RED}Invalid input. Please enter 0, 50, or 100.{Colors.END}\n")


def get_compositionality_failure() -> bool:
    """Get compositionality failure flag."""
    print(f"\n{Colors.YELLOW}Compositionality Failure (decomposed systems only):{Colors.END}")
    print("  TRUE if: Sub-questions scored ≥1 BUT final answer scored 0")
    print("  FALSE otherwise")
    
    choice = input(f"{Colors.GREEN}Is this a compositionality failure? (y/n): {Colors.END}").strip().lower()
    return choice in ['y', 'yes', 't', 'true']


def score_baseline(baseline: str, question_type: str, answer_data: Dict) -> Dict:
    """Score a single baseline answer."""
    print(f"\n{Colors.BOLD}{Colors.GREEN}Scoring {baseline}...{Colors.END}\n")
    
    completeness = get_completeness_score()
    correctness = get_correctness()
    citation_coverage = get_citation_coverage()
    
    compositionality_failure = False
    if baseline in ['B1', 'B2', 'B2-NoState']:
        compositionality_failure = get_compositionality_failure()
    
    notes = input(f"\n{Colors.GREEN}Optional notes: {Colors.END}").strip()
    
    score = {
        'completeness': completeness,
        'correctness': correctness,
        'citation_coverage': citation_coverage,
        'compositionality_failure': compositionality_failure,
        'notes': notes
    }
    
    # Add sub_question_scores if applicable
    if baseline in ['B1', 'B2', 'B2-NoState'] and answer_data.get('sub_questions'):
        num_subs = len(answer_data['sub_questions'])
        print(f"\n{Colors.CYAN}Sub-questions: {num_subs}{Colors.END}")
        print("Quick score all sub-questions (0-2 each, or press Enter to skip):")
        
        sub_input = input(f"{Colors.GREEN}Enter scores separated by spaces (e.g., '2 2 1'): {Colors.END}").strip()
        if sub_input:
            try:
                sub_scores = [int(x) for x in sub_input.split()]
                if len(sub_scores) == num_subs and all(s in [0, 1, 2] for s in sub_scores):
                    score['sub_question_scores'] = sub_scores
                else:
                    score['sub_question_scores'] = []
            except ValueError:
                score['sub_question_scores'] = []
        else:
            score['sub_question_scores'] = []
    
    return score


def score_question(question_data: Dict, gold_data: Dict) -> Dict:
    """Score all baselines for a single question."""
    question_id = question_data['question_id']
    question_text = question_data['question']
    question_type = question_data['type']
    
    clear_screen()
    print_header(f"Question {question_id}")
    
    print_section("QUESTION", question_text, Colors.BOLD)
    print_section("TYPE", question_type.upper(), Colors.CYAN)
    
    if gold_data:
        print_section("GOLD ANSWER", gold_data.get('gold_answer', 'N/A'), Colors.GREEN)
    
    input(f"\n{Colors.YELLOW}Press Enter to see baseline answers...{Colors.END}")
    
    # Show all answers first
    clear_screen()
    print_header(f"Question {question_id} - All Answers")
    
    baselines = ['B0', 'B1', 'B2', 'B2-NoState']
    for baseline in baselines:
        if baseline in question_data['baselines']:
            show_answer(baseline, question_data['baselines'][baseline])
    
    input(f"\n{Colors.YELLOW}Press Enter to start scoring...{Colors.END}")
    
    # Score each baseline
    scores = {}
    for baseline in baselines:
        if baseline not in question_data['baselines']:
            continue
        
        clear_screen()
        print_header(f"Question {question_id} - Scoring {baseline}")
        
        # Show the specific answer again
        show_answer(baseline, question_data['baselines'][baseline], truncate=False)
        
        if gold_data:
            print_section("GOLD ANSWER (for reference)", 
                         truncate_text(gold_data.get('gold_answer', 'N/A'), 200), 
                         Colors.GREEN)
        
        scores[baseline] = score_baseline(baseline, question_type, question_data['baselines'][baseline])
    
    return {
        'question_id': question_id,
        'question_text': question_text,
        'type': question_type,
        'baselines': scores
    }


def load_evaluation_results(results_path: Path) -> Dict:
    """Load evaluation results JSON."""
    with open(results_path, 'r') as f:
        return json.load(f)


def load_questions_for_gold(questions_path: Path) -> Dict:
    """Load questions JSON to get gold answers."""
    if questions_path.exists():
        with open(questions_path, 'r') as f:
            data = json.load(f)
            # Create lookup dict
            return {q['question_id']: q for q in data.get('questions', [])}
    return {}


def save_scores(scores: List[Dict], output_path: Path):
    """Save manual scores to JSON."""
    output = {
        'scoring_info': {
            'version': '1.0',
            'rubric': 'See docs/EVALUATION_RUBRIC.md',
            'scorer': 'Manual',
            'date': '2025-12-30',
            'notes': 'Manual scoring using interactive assistant'
        },
        'questions': scores
    }
    
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"\n{Colors.GREEN}✓ Scores saved to: {output_path}{Colors.END}")


def main():
    """Main interactive scoring flow."""
    if len(sys.argv) < 2:
        print("Usage: python interactive_scorer.py evaluation_results_TIMESTAMP.json")
        print("\nExample:")
        print("  python interactive_scorer.py evaluation_results_20251230_192806.json")
        return
    
    results_filename = sys.argv[1]
    results_path = Path(__file__).parent.parent / "data" / "evaluation" / "results" / results_filename
    
    if not results_path.exists():
        print(f"ERROR: Results file not found: {results_path}")
        return
    
    # Load data
    print("Loading evaluation results...")
    eval_results = load_evaluation_results(results_path)
    
    # Try to load gold answers
    questions_path = Path(__file__).parent.parent / "data" / "evaluation" / "questions.json"
    gold_answers = load_questions_for_gold(questions_path)
    
    questions = eval_results.get('results', [])
    total = len(questions)
    
    clear_screen()
    print_header("Interactive Scoring Assistant")
    
    print(f"{Colors.CYAN}Results file:{Colors.END} {results_filename}")
    print(f"{Colors.CYAN}Total questions:{Colors.END} {total}")
    print(f"{Colors.CYAN}Gold answers loaded:{Colors.END} {len(gold_answers) > 0}")
    
    print(f"\n{Colors.YELLOW}Instructions:{Colors.END}")
    print("  • Review each baseline answer")
    print("  • Compare with gold answer")
    print("  • Score: completeness (0-2), correctness (C/P/I), citations (0/50/100)")
    print("  • Look for compositionality failures (B1 especially)")
    print("  • Press Ctrl+C anytime to save and exit")
    
    input(f"\n{Colors.GREEN}Press Enter to start scoring...{Colors.END}")
    
    # Score questions
    all_scores = []
    
    try:
        for i, question in enumerate(questions, 1):
            clear_screen()
            print(f"{Colors.CYAN}Progress: {i}/{total}{Colors.END}\n")
            
            question_id = question['question_id']
            gold_data = gold_answers.get(question_id, {})
            
            scores = score_question(question, gold_data)
            all_scores.append(scores)
            
            print(f"\n{Colors.GREEN}✓ Question {question_id} scored!{Colors.END}")
            
            if i < total:
                cont = input(f"\n{Colors.YELLOW}Continue to next question? (y/n): {Colors.END}").strip().lower()
                if cont not in ['y', 'yes', '']:
                    break
    
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Interrupted by user. Saving progress...{Colors.END}")
    
    # Save scores
    if all_scores:
        timestamp = results_filename.replace('evaluation_results_', '').replace('.json', '')
        output_path = results_path.parent / f"manual_scores_{timestamp}.json"
        save_scores(all_scores, output_path)
        
        print(f"\n{Colors.GREEN}✓ Scored {len(all_scores)}/{total} questions{Colors.END}")
        print(f"\n{Colors.BOLD}Next steps:{Colors.END}")
        print(f"1. Review scores in: {output_path.name}")
        print(f"2. Run: python scripts/compute_metrics.py {results_filename}")
    else:
        print(f"\n{Colors.RED}No scores saved.{Colors.END}")


if __name__ == "__main__":
    main()

