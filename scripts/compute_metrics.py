"""Compute aggregated metrics from manual scoring.

Takes evaluation results + manual scores and produces final metrics table.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List


def load_evaluation_results(results_path: Path) -> Dict:
    """Load evaluation results JSON."""
    with open(results_path, 'r') as f:
        return json.load(f)


def load_manual_scores(scores_path: Path) -> Dict:
    """Load manual scores JSON.
    
    Expected format:
    {
      "questions": [
        {
          "question_id": "q1",
          "baselines": {
            "B0": {"completeness": 0, "correctness": "Incorrect", "citation_coverage": 0},
            "B1": {"completeness": 1, "correctness": "Partially Correct", "citation_coverage": 50},
            ...
          }
        }
      ]
    }
    """
    with open(scores_path, 'r') as f:
        return json.load(f)


def compute_aggregated_metrics(manual_scores: Dict, eval_results: Dict) -> Dict:
    """Compute aggregated metrics across all questions."""
    
    baselines = ['B0', 'B1', 'B2', 'B2-NoState']
    
    # Initialize accumulators
    metrics = {
        baseline: {
            'completeness_scores': [],
            'correctness_counts': {'Correct': 0, 'Partially Correct': 0, 'Incorrect': 0},
            'citation_coverage_scores': [],
            'compositionality_failures': 0,
            'total_decomposed': 0
        }
        for baseline in baselines
    }
    
    # Collect scores
    for question in manual_scores.get('questions', []):
        question_id = question['question_id']
        
        for baseline in baselines:
            if baseline not in question.get('baselines', {}):
                continue
            
            scores = question['baselines'][baseline]
            
            # Completeness
            completeness = scores.get('completeness', 0)
            metrics[baseline]['completeness_scores'].append(completeness)
            
            # Correctness
            correctness = scores.get('correctness', 'Incorrect')
            if correctness in metrics[baseline]['correctness_counts']:
                metrics[baseline]['correctness_counts'][correctness] += 1
            
            # Citation coverage
            citation_coverage = scores.get('citation_coverage', 0)
            metrics[baseline]['citation_coverage_scores'].append(citation_coverage)
            
            # Compositionality failure (for decomposed systems)
            if baseline in ['B1', 'B2', 'B2-NoState']:
                metrics[baseline]['total_decomposed'] += 1
                
                # Check if this is a compositionality failure
                # (sub-questions answerable but final fails)
                if scores.get('compositionality_failure', False):
                    metrics[baseline]['compositionality_failures'] += 1
    
    # Compute averages
    aggregated = {}
    
    for baseline in baselines:
        m = metrics[baseline]
        
        # Avg completeness
        avg_completeness = (
            sum(m['completeness_scores']) / len(m['completeness_scores'])
            if m['completeness_scores'] else 0
        )
        
        # Correctness percentage
        total_questions = sum(m['correctness_counts'].values())
        correct_count = m['correctness_counts']['Correct']
        partial_count = m['correctness_counts']['Partially Correct']
        correctness_pct = (
            (correct_count + partial_count * 0.5) / total_questions * 100
            if total_questions > 0 else 0
        )
        
        # Avg citation coverage
        avg_citation = (
            sum(m['citation_coverage_scores']) / len(m['citation_coverage_scores'])
            if m['citation_coverage_scores'] else 0
        )
        
        # Compositionality failure rate
        comp_failure_rate = (
            m['compositionality_failures'] / m['total_decomposed'] * 100
            if m['total_decomposed'] > 0 else None
        )
        
        aggregated[baseline] = {
            'avg_completeness': round(avg_completeness, 2),
            'correctness_pct': round(correctness_pct, 1),
            'avg_citation_coverage': round(avg_citation, 1),
            'compositionality_failure_rate': round(comp_failure_rate, 1) if comp_failure_rate is not None else 'N/A',
            'total_questions': total_questions
        }
    
    return aggregated


def print_results_table(aggregated: Dict):
    """Print results in markdown table format."""
    print("\n" + "=" * 80)
    print("EVALUATION RESULTS")
    print("=" * 80)
    
    print("\n## Aggregated Metrics\n")
    
    # Markdown table
    print("| Metric                     | B0    | B1    | B2    | B2-NoState |")
    print("| -------------------------- | ----- | ----- | ----- | ---------- |")
    
    # Avg Completeness
    print(f"| Avg Completeness (0-2)     | "
          f"{aggregated['B0']['avg_completeness']:.2f}  | "
          f"{aggregated['B1']['avg_completeness']:.2f}  | "
          f"{aggregated['B2']['avg_completeness']:.2f}  | "
          f"{aggregated['B2-NoState']['avg_completeness']:.2f}   |")
    
    # Correctness
    print(f"| Correctness (%)            | "
          f"{aggregated['B0']['correctness_pct']:.1f}% | "
          f"{aggregated['B1']['correctness_pct']:.1f}% | "
          f"{aggregated['B2']['correctness_pct']:.1f}% | "
          f"{aggregated['B2-NoState']['correctness_pct']:.1f}%  |")
    
    # Compositionality Failure
    print(f"| Compositionality Failure   | "
          f"N/A   | "
          f"{aggregated['B1']['compositionality_failure_rate']}%  | "
          f"{aggregated['B2']['compositionality_failure_rate']}%  | "
          f"{aggregated['B2-NoState']['compositionality_failure_rate']}%   |")
    
    # Citation Coverage
    print(f"| Citation Coverage (%)      | "
          f"{aggregated['B0']['avg_citation_coverage']:.1f}% | "
          f"{aggregated['B1']['avg_citation_coverage']:.1f}% | "
          f"{aggregated['B2']['avg_citation_coverage']:.1f}% | "
          f"{aggregated['B2-NoState']['avg_citation_coverage']:.1f}%  |")
    
    print("\n" + "-" * 80)
    print(f"Total questions evaluated: {aggregated['B0']['total_questions']}")
    print("-" * 80)


def print_per_question_type_breakdown(manual_scores: Dict):
    """Print breakdown by question type."""
    
    question_types = {}
    
    for question in manual_scores.get('questions', []):
        q_type = question.get('type', 'general')
        
        if q_type not in question_types:
            question_types[q_type] = {
                'count': 0,
                'B0': [], 'B1': [], 'B2': [], 'B2-NoState': []
            }
        
        question_types[q_type]['count'] += 1
        
        for baseline in ['B0', 'B1', 'B2', 'B2-NoState']:
            if baseline in question.get('baselines', {}):
                completeness = question['baselines'][baseline].get('completeness', 0)
                question_types[q_type][baseline].append(completeness)
    
    print("\n## Breakdown by Question Type\n")
    
    for q_type, data in question_types.items():
        print(f"### {q_type.capitalize()} Questions (n={data['count']})\n")
        
        print("| Baseline   | Avg Completeness |")
        print("| ---------- | ---------------- |")
        
        for baseline in ['B0', 'B1', 'B2', 'B2-NoState']:
            scores = data[baseline]
            avg = sum(scores) / len(scores) if scores else 0
            print(f"| {baseline:<10} | {avg:.2f}             |")
        
        print()


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python compute_metrics.py <evaluation_results.json> [manual_scores.json]")
        print("\nIf manual_scores.json not provided, will look for:")
        print("  data/evaluation/results/manual_scores.json")
        return
    
    # Load evaluation results
    results_path = Path(sys.argv[1])
    if not results_path.is_absolute():
        results_path = Path(__file__).parent.parent / "data" / "evaluation" / "results" / results_path
    
    if not results_path.exists():
        print(f"ERROR: Results file not found: {results_path}")
        return
    
    eval_results = load_evaluation_results(results_path)
    print(f"Loaded evaluation results: {results_path.name}")
    
    # Load manual scores
    if len(sys.argv) >= 3:
        scores_path = Path(sys.argv[2])
    else:
        scores_path = Path(__file__).parent.parent / "data" / "evaluation" / "results" / "manual_scores.json"
    
    if not scores_path.exists():
        print(f"\nERROR: Manual scores file not found: {scores_path}")
        print("\nPlease create manual_scores.json using the evaluation rubric.")
        print("See docs/EVALUATION_RUBRIC.md for scoring guidelines.")
        return
    
    manual_scores = load_manual_scores(scores_path)
    print(f"Loaded manual scores: {scores_path.name}")
    
    # Compute metrics
    aggregated = compute_aggregated_metrics(manual_scores, eval_results)
    
    # Print results
    print_results_table(aggregated)
    print_per_question_type_breakdown(manual_scores)
    
    # Save aggregated results
    output_path = results_path.parent / f"aggregated_metrics_{results_path.stem}.json"
    with open(output_path, 'w') as f:
        json.dump(aggregated, f, indent=2)
    
    print(f"\nAggregated metrics saved to: {output_path}")


if __name__ == "__main__":
    main()


