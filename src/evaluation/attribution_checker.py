"""Citation support checker: verify that citations actually support claims."""

from typing import Dict, List, Tuple, Optional
from ..utils.llm_factory import create_llm, create_llm_from_config
import numpy as np

# LangChain imports - latest version
from langchain_openai import OpenAIEmbeddings
from langchain_community.embeddings import HuggingFaceEmbeddings


class AttributionChecker:
    """Check if cited evidence supports claims."""
    
    def __init__(
        self,
        method: str = "llm-based",
        llm_model: str = "gpt-4",
        similarity_threshold: float = 0.7,
        provider: str = "openai",
        config: Optional[dict] = None
    ):
        """
        Initialize attribution checker.
        
        Args:
            method: "llm-based" or "heuristic"
            llm_model: LLM model for LLM-based checking
            similarity_threshold: Threshold for heuristic method
            provider: LLM provider ("openai" or "ollama")
            config: Optional config dict (if provided, overrides other params)
        """
        self.method = method
        self.similarity_threshold = similarity_threshold
        
        if method == "llm-based":
            if config:
                self.llm = create_llm_from_config(config, llm_type="attribution")
            else:
                self.llm = create_llm(provider=provider, model=llm_model, temperature=0.0)
        elif method == "heuristic":
            # Use sentence-transformers for local embeddings (no API key needed)
            self.embeddings = HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2"  # Fast, local model
            )
        else:
            raise ValueError(f"Unknown method: {method}")
    
    def check_attribution(
        self,
        claim: str,
        evidence: str,
        citation: Dict
    ) -> Dict:
        """
        Check if evidence supports claim.
        
        Args:
            claim: The claim being made
            evidence: Cited evidence text
            citation: Citation metadata
            
        Returns:
            Dict with 'support_level' (supported/partially/unsupported) and 'score'
        """
        if self.method == "llm-based":
            return self._llm_check(claim, evidence)
        else:
            return self._heuristic_check(claim, evidence)
    
    def _llm_check(self, claim: str, evidence: str) -> Dict:
        """LLM-based attribution check."""
        prompt = f"""You are evaluating whether a cited evidence span actually supports a claim made in an academic paper answer.

Claim: {claim}

Cited Evidence: {evidence}

Does the evidence support the claim? Respond with one of:
- "supported": The evidence clearly and directly supports the claim
- "partially_supported": The evidence partially supports the claim but may be incomplete or require interpretation
- "unsupported": The evidence does not support the claim or contradicts it

Response (only one word: supported, partially_supported, or unsupported):"""
        
        # Use invoke for latest LangChain API
        response_obj = self.llm.invoke(prompt)
        response = (response_obj.content if hasattr(response_obj, 'content') else str(response_obj)).strip().lower()
        
        # Map response to support level
        if "supported" in response and "partially" not in response and "un" not in response:
            support_level = "supported"
            score = 1.0
        elif "partially" in response:
            support_level = "partially_supported"
            score = 0.5
        else:
            support_level = "unsupported"
            score = 0.0
        
        return {
            "support_level": support_level,
            "score": score,
            "method": "llm-based"
        }
    
    def _heuristic_check(self, claim: str, evidence: str) -> Dict:
        """Heuristic attribution check using semantic similarity."""
        # Embed claim and evidence
        claim_embedding = self.embeddings.embed_query(claim)
        evidence_embedding = self.embeddings.embed_query(evidence)
        
        # Compute cosine similarity
        similarity = np.dot(claim_embedding, evidence_embedding) / (
            np.linalg.norm(claim_embedding) * np.linalg.norm(evidence_embedding)
        )
        
        # Determine support level
        if similarity >= self.similarity_threshold:
            support_level = "supported"
        elif similarity >= self.similarity_threshold * 0.7:
            support_level = "partially_supported"
        else:
            support_level = "unsupported"
        
        return {
            "support_level": support_level,
            "score": float(similarity),
            "method": "heuristic"
        }
    
    def check_multiple(
        self,
        claims_with_evidence: List[Tuple[str, str, Dict]]
    ) -> List[Dict]:
        """
        Check multiple claim-evidence pairs.
        
        Args:
            claims_with_evidence: List of (claim, evidence, citation) tuples
            
        Returns:
            List of check results
        """
        results = []
        for claim, evidence, citation in claims_with_evidence:
            result = self.check_attribution(claim, evidence, citation)
            result["claim"] = claim
            result["citation"] = citation
            results.append(result)
        return results

