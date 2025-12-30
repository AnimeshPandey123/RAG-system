"""Reranking module using cross-encoder models."""

from typing import List, Tuple, Optional
import os

# LangChain imports - latest version
from langchain_core.documents import Document


class CrossEncoderReranker:
    """Reranker using sentence-transformers cross-encoder (primary)."""
    
    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        use_gpu: bool = False
    ):
        """
        Initialize cross-encoder reranker.
        
        Args:
            model_name: Cross-encoder model name (locked version for reproducibility)
            use_gpu: Whether to use GPU
        """
        self.model_name = model_name
        self.use_gpu = use_gpu
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Lazy load the model."""
        try:
            from sentence_transformers import CrossEncoder
            self.model = CrossEncoder(
                self.model_name,
                device="cuda" if self.use_gpu else "cpu"
            )
        except ImportError:
            raise ImportError(
                "sentence-transformers is required for reranking. "
                "Install with: pip install sentence-transformers"
            )
    
    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: Optional[int] = None
    ) -> List[Tuple[Document, float]]:
        """
        Rerank documents for a query.
        
        Args:
            query: Query text
            documents: List of documents to rerank
            top_k: Number of top documents to return (None = all)
            
        Returns:
            List of (Document, score) tuples, sorted by score descending
        """
        if not documents:
            return []
        
        if self.model is None:
            self._load_model()
        
        # Prepare pairs for cross-encoder
        pairs = [[query, doc.page_content] for doc in documents]
        
        # Get scores
        scores = self.model.predict(pairs)
        
        # Combine documents with scores
        doc_scores = list(zip(documents, scores))
        
        # Sort by score (descending)
        doc_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Return top_k if specified
        if top_k is not None:
            return doc_scores[:top_k]
        
        return doc_scores


class CohereReranker:
    """Optional Cohere API reranker."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "rerank-english-v3.0"
    ):
        """
        Initialize Cohere reranker.
        
        Args:
            api_key: Cohere API key (or set COHERE_API_KEY env var)
            model: Cohere rerank model name
        """
        self.api_key = api_key or os.getenv("COHERE_API_KEY")
        self.model = model
        
        if not self.api_key:
            raise ValueError(
                "Cohere API key required. Set COHERE_API_KEY env var or pass api_key."
            )
        
        try:
            import cohere
            self.client = cohere.Client(api_key=self.api_key)
        except ImportError:
            raise ImportError(
                "cohere package is required. Install with: pip install cohere"
            )
    
    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: Optional[int] = None
    ) -> List[Tuple[Document, float]]:
        """
        Rerank documents using Cohere API.
        
        Args:
            query: Query text
            documents: List of documents to rerank
            top_k: Number of top documents to return
            
        Returns:
            List of (Document, score) tuples
        """
        if not documents:
            return []
        
        # Prepare documents for Cohere
        doc_texts = [doc.page_content for doc in documents]
        
        # Call Cohere rerank API
        response = self.client.rerank(
            model=self.model,
            query=query,
            documents=doc_texts,
            top_n=top_k or len(documents)
        )
        
        # Map results back to documents
        results = []
        for result in response.results:
            doc_idx = result.index
            doc = documents[doc_idx]
            score = result.relevance_score
            results.append((doc, score))
        
        return results


class Reranker:
    """Unified reranker interface (primary: CrossEncoder, optional: Cohere)."""
    
    def __init__(
        self,
        method: str = "cross-encoder",
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        use_cohere: bool = False,
        cohere_api_key: Optional[str] = None
    ):
        """
        Initialize reranker.
        
        Args:
            method: "cross-encoder" (primary) or "cohere" (optional)
            model_name: Cross-encoder model name
            use_cohere: Whether to use Cohere (adds external dependency)
            cohere_api_key: Cohere API key if using Cohere
        """
        self.method = method
        
        if method == "cross-encoder" or not use_cohere:
            self.reranker = CrossEncoderReranker(model_name=model_name)
        elif method == "cohere" and use_cohere:
            self.reranker = CohereReranker(api_key=cohere_api_key)
        else:
            raise ValueError(f"Unknown reranker method: {method}")
    
    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: Optional[int] = None
    ) -> List[Tuple[Document, float]]:
        """
        Rerank documents.
        
        Args:
            query: Query text
            documents: List of documents
            top_k: Number of top documents to return
            
        Returns:
            List of (Document, score) tuples
        """
        return self.reranker.rerank(query, documents, top_k)

