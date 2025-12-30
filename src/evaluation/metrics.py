"""Accurate evaluation metrics for RAG system."""

from typing import List, Dict, Optional, Tuple
from .attribution_checker import AttributionChecker


class EvaluationMetrics:
    """Compute evaluation metrics."""
    
    def __init__(self, attribution_checker: AttributionChecker):
        """
        Initialize metrics calculator.
        
        Args:
            attribution_checker: AttributionChecker instance
        """
        self.attribution_checker = attribution_checker
    
    def compute_attribution_precision(
        self,
        claims_with_evidence: List[Tuple[str, str, Dict]]
    ) -> Dict:
        """
        Compute attribution precision: % of claims where citation actually supports claim.
        
        Args:
            claims_with_evidence: List of (claim, evidence, citation) tuples
            
        Returns:
            Dict with precision score and breakdown
        """
        if not claims_with_evidence:
            return {
                "precision": 0.0,
                "total_claims": 0,
                "supported": 0,
                "partially_supported": 0,
                "unsupported": 0
            }
        
        results = self.attribution_checker.check_multiple(claims_with_evidence)
        
        supported = sum(1 for r in results if r["support_level"] == "supported")
        partially = sum(1 for r in results if r["support_level"] == "partially_supported")
        unsupported = sum(1 for r in results if r["support_level"] == "unsupported")
        
        total = len(results)
        precision = (supported + partially * 0.5) / total if total > 0 else 0.0
        
        return {
            "precision": precision,
            "total_claims": total,
            "supported": supported,
            "partially_supported": partially,
            "unsupported": unsupported,
            "details": results
        }
    
    def compute_attribution_recall(
        self,
        gold_facts: List[Dict],
        answer_claims: List[Dict]
    ) -> Dict:
        """
        Compute attribution recall: % of gold facts that appear with correct citation.
        
        Args:
            gold_facts: List of gold fact dicts with 'fact' and 'citation'
            answer_claims: List of answer claim dicts with 'claim' and 'citation'
            
        Returns:
            Dict with recall score and breakdown
        """
        if not gold_facts:
            return {
                "recall": 0.0,
                "total_gold_facts": 0,
                "found_with_citation": 0,
                "found_without_citation": 0,
                "not_found": 0
            }
        
        found_with_citation = 0
        found_without_citation = 0
        not_found = 0
        
        for gold_fact in gold_facts:
            gold_text = gold_fact.get("fact", "").lower()
            gold_citation = gold_fact.get("citation", {})
            
            # Check if fact appears in answer
            found = False
            correct_citation = False
            
            for claim_dict in answer_claims:
                claim_text = claim_dict.get("claim", "").lower()
                claim_citation = claim_dict.get("citation", {})
                
                # Simple text matching (could be improved with semantic similarity)
                if gold_text in claim_text or claim_text in gold_text:
                    found = True
                    # Check if citation matches
                    if (claim_citation.get("page") == gold_citation.get("page") and
                        claim_citation.get("section") == gold_citation.get("section")):
                        correct_citation = True
                        break
            
            if found and correct_citation:
                found_with_citation += 1
            elif found:
                found_without_citation += 1
            else:
                not_found += 1
        
        total = len(gold_facts)
        recall = found_with_citation / total if total > 0 else 0.0
        
        return {
            "recall": recall,
            "total_gold_facts": total,
            "found_with_citation": found_with_citation,
            "found_without_citation": found_without_citation,
            "not_found": not_found
        }
    
    def compute_completeness(
        self,
        expected_dimensions: List[str],
        answered_dimensions: List[str]
    ) -> Dict:
        """
        Compute completeness: % of sub-questions/dimensions answered.
        
        Args:
            expected_dimensions: List of expected dimensions
            answered_dimensions: List of dimensions that were answered
            
        Returns:
            Dict with completeness score
        """
        if not expected_dimensions:
            return {
                "completeness": 0.0,
                "total_dimensions": 0,
                "answered": 0
            }
        
        answered_set = set(answered_dimensions)
        expected_set = set(expected_dimensions)
        
        answered_count = len(answered_set & expected_set)
        total = len(expected_set)
        
        completeness = answered_count / total if total > 0 else 0.0
        
        return {
            "completeness": completeness,
            "total_dimensions": total,
            "answered": answered_count,
            "missing": total - answered_count
        }
    
    def compute_hallucination_breakdown(
        self,
        claims_with_evidence: List[Tuple[str, str, Dict]]
    ) -> Dict:
        """
        Compute hallucination breakdown: unsupported-cited vs unsupported-uncited.
        
        Args:
            claims_with_evidence: List of (claim, evidence, citation) tuples
                (evidence can be None for uncited claims)
            
        Returns:
            Dict with hallucination breakdown
        """
        if not claims_with_evidence:
            return {
                "total_claims": 0,
                "unsupported_cited": 0,
                "unsupported_uncited": 0,
                "supported": 0
            }
        
        unsupported_cited = 0
        unsupported_uncited = 0
        supported = 0
        
        for claim, evidence, citation in claims_with_evidence:
            if evidence is None or not evidence.strip():
                # Uncited claim
                unsupported_uncited += 1
            else:
                # Check if citation supports claim
                result = self.attribution_checker.check_attribution(claim, evidence, citation)
                if result["support_level"] == "unsupported":
                    unsupported_cited += 1
                else:
                    supported += 1
        
        total = len(claims_with_evidence)
        
        return {
            "total_claims": total,
            "unsupported_cited": unsupported_cited,
            "unsupported_uncited": unsupported_uncited,
            "supported": supported,
            "hallucination_rate": (unsupported_cited + unsupported_uncited) / total if total > 0 else 0.0
        }
    
    def compute_retrieval_quality(
        self,
        retrieved_docs: List,
        gold_passages: List[Dict],
        k: int = 5
    ) -> Dict:
        """
        Compute retrieval quality: Hit@k and Recall@k.
        
        Args:
            retrieved_docs: List of retrieved documents
            gold_passages: List of gold passage dicts with 'page' and 'section'
            k: k for Hit@k and Recall@k
            
        Returns:
            Dict with Hit@k and Recall@k scores
        """
        if not gold_passages:
            return {
                "hit_at_k": 0.0,
                "recall_at_k": 0.0,
                "k": k
            }
        
        # Create set of gold passage identifiers
        gold_ids = set()
        for passage in gold_passages:
            page = passage.get("page")
            section = passage.get("section", "")
            gold_ids.add((page, section))
        
        # Check retrieved documents
        retrieved_ids = set()
        for doc in retrieved_docs[:k]:
            page = doc.metadata.get("page")
            section = doc.metadata.get("section", "")
            retrieved_ids.add((page, section))
        
        # Compute metrics
        hits = len(gold_ids & retrieved_ids)
        hit_at_k = 1.0 if hits > 0 else 0.0
        recall_at_k = hits / len(gold_ids) if gold_ids else 0.0
        
        return {
            "hit_at_k": hit_at_k,
            "recall_at_k": recall_at_k,
            "hits": hits,
            "total_gold": len(gold_ids),
            "k": k
        }
    
    def compute_all_metrics(
        self,
        answer_result: Dict,
        gold_data: Dict
    ) -> Dict:
        """
        Compute all metrics for an answer.
        
        Args:
            answer_result: Result from generator with 'structured' claims
            gold_data: Gold standard data with expected facts and dimensions
            
        Returns:
            Dict with all computed metrics
        """
        # Extract claims with evidence
        structured = answer_result.get("structured", [])
        claims_with_evidence = [
            (
                claim.get("claim", ""),
                claim.get("evidence", ""),
                claim.get("citation", {})
            )
            for claim in structured
        ]
        
        # Compute metrics
        attribution_precision = self.compute_attribution_precision(claims_with_evidence)
        completeness = self.compute_completeness(
            gold_data.get("expected_dimensions", []),
            [claim.get("dimension", "") for claim in structured]
        )
        hallucination_breakdown = self.compute_hallucination_breakdown(claims_with_evidence)
        
        # Attribution recall (if gold facts available)
        attribution_recall = None
        if gold_data.get("expected_facts"):
            attribution_recall = self.compute_attribution_recall(
                gold_data["expected_facts"],
                structured
            )
        
        # Retrieval quality (if gold passages available)
        retrieval_quality = None
        if gold_data.get("gold_evidence") and answer_result.get("sources"):
            gold_passages = []
            for dim, passages in gold_data["gold_evidence"].items():
                gold_passages.extend(passages)
            
            retrieval_quality = self.compute_retrieval_quality(
                answer_result["sources"],
                gold_passages,
                k=5
            )
        
        return {
            "attribution_precision": attribution_precision,
            "attribution_recall": attribution_recall,
            "completeness": completeness,
            "hallucination_breakdown": hallucination_breakdown,
            "retrieval_quality": retrieval_quality
        }


