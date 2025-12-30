"""Evaluation runner comparing baseline vs decomposed RAG variants."""

import json
from typing import List, Dict
from .dataset import EvaluationDataset
from .metrics import EvaluationMetrics
from .attribution_checker import AttributionChecker


class Evaluator:
    """Run evaluation comparing different RAG variants."""
    
    def __init__(
        self,
        dataset_path: str = "./data/evaluation",
        attribution_method: str = "llm-based"
    ):
        """
        Initialize evaluator.
        
        Args:
            dataset_path: Path to evaluation dataset
            attribution_method: Method for attribution checking
        """
        self.dataset = EvaluationDataset(dataset_path)
        self.dataset.load_dataset()
        
        self.attribution_checker = AttributionChecker(method=attribution_method)
        self.metrics = EvaluationMetrics(self.attribution_checker)
    
    def evaluate_variant(
        self,
        variant_name: str,
        answer_generator,
        questions: List[Dict]
    ) -> Dict:
        """
        Evaluate a RAG variant.
        
        Args:
            variant_name: Name of the variant (e.g., "baseline", "decomposed")
            answer_generator: Function that takes (question, paper_id) and returns answer
            questions: List of question dictionaries
            
        Returns:
            Dict with evaluation results
        """
        results = []
        
        for question in questions:
            question_id = question.get("question_id")
            paper_id = question.get("paper_id")
            question_text = question.get("question")
            
            try:
                # Generate answer
                answer_result = answer_generator(question_text, paper_id)
                
                # Compute metrics
                gold_data = {
                    "expected_dimensions": question.get("expected_dimensions", []),
                    "expected_facts": question.get("expected_facts", {}),
                    "gold_evidence": question.get("gold_evidence", {})
                }
                
                metrics = self.metrics.compute_all_metrics(answer_result, gold_data)
                
                results.append({
                    "question_id": question_id,
                    "question": question_text,
                    "answer": answer_result.get("answer", ""),
                    "metrics": metrics
                })
            except Exception as e:
                print(f"Error evaluating question {question_id}: {e}")
                results.append({
                    "question_id": question_id,
                    "question": question_text,
                    "error": str(e),
                    "metrics": None
                })
        
        # Aggregate metrics
        aggregated = self._aggregate_metrics(results)
        
        return {
            "variant": variant_name,
            "results": results,
            "aggregated_metrics": aggregated
        }
    
    def _aggregate_metrics(self, results: List[Dict]) -> Dict:
        """Aggregate metrics across all questions."""
        if not results:
            return {}
        
        # Collect all metric values
        attribution_precisions = []
        completions = []
        hallucination_rates = []
        hit_at_ks = []
        recall_at_ks = []
        
        for result in results:
            if result.get("metrics"):
                metrics = result["metrics"]
                
                if metrics.get("attribution_precision"):
                    attribution_precisions.append(
                        metrics["attribution_precision"]["precision"]
                    )
                
                if metrics.get("completeness"):
                    completions.append(metrics["completeness"]["completeness"])
                
                if metrics.get("hallucination_breakdown"):
                    hallucination_rates.append(
                        metrics["hallucination_breakdown"]["hallucination_rate"]
                    )
                
                if metrics.get("retrieval_quality"):
                    hit_at_ks.append(metrics["retrieval_quality"]["hit_at_k"])
                    recall_at_ks.append(metrics["retrieval_quality"]["recall_at_k"])
        
        # Compute averages
        aggregated = {}
        
        if attribution_precisions:
            aggregated["avg_attribution_precision"] = sum(attribution_precisions) / len(attribution_precisions)
        
        if completions:
            aggregated["avg_completeness"] = sum(completions) / len(completions)
        
        if hallucination_rates:
            aggregated["avg_hallucination_rate"] = sum(hallucination_rates) / len(hallucination_rates)
        
        if hit_at_ks:
            aggregated["avg_hit_at_k"] = sum(hit_at_ks) / len(hit_at_ks)
        
        if recall_at_ks:
            aggregated["avg_recall_at_k"] = sum(recall_at_ks) / len(recall_at_ks)
        
        return aggregated
    
    def compare_variants(
        self,
        variants: Dict[str, callable],
        question_type: str = None
    ) -> Dict:
        """
        Compare multiple RAG variants.
        
        Args:
            variants: Dict mapping variant names to answer generator functions
            question_type: Optional filter for question type
            
        Returns:
            Dict with comparison results
        """
        questions = self.dataset.get_questions(question_type)
        
        comparison = {}
        
        for variant_name, generator in variants.items():
            print(f"Evaluating variant: {variant_name}")
            results = self.evaluate_variant(variant_name, generator, questions)
            comparison[variant_name] = results
        
        return comparison
    
    def save_results(self, results: Dict, output_path: str):
        """Save evaluation results to JSON file."""
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        print(f"Results saved to {output_path}")


