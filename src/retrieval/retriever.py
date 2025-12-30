"""Retriever with dense similarity search (MIPS) and hybrid retrieval support."""

from typing import List, Dict, Optional
from .vector_store import VectorStore as VS

# LangChain imports - latest version
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever

# EnsembleRetriever location varies by version
try:
    from langchain.retrievers import EnsembleRetriever
except ImportError:
    try:
        from langchain_community.retrievers import EnsembleRetriever
    except ImportError:
        # Fallback: create simple ensemble manually
        EnsembleRetriever = None


class BaseRetriever:
    """Base retriever with dense similarity search (MIPS)."""
    
    def __init__(self, vector_store: VS, k: int = 5):
        """
        Initialize retriever.
        
        Args:
            vector_store: VectorStore instance
            k: Number of documents to retrieve
        """
        self.vector_store = vector_store
        self.k = k
        self.retriever = vector_store.get_retriever(k=k)
    
    def retrieve(
        self, 
        query: str, 
        filter: Optional[dict] = None,
        exclude_sections: Optional[List[str]] = None,
        boost_sections: Optional[List[str]] = None
    ) -> List[Document]:
        """
        Retrieve documents for query with section filtering.
        
        Args:
            query: Query text
            filter: Optional metadata filter
            exclude_sections: Sections to exclude from results
            boost_sections: Sections to prioritize in results
            
        Returns:
            List of Document objects
        """
        # Get more candidates for filtering
        k_candidates = self.k * 3 if exclude_sections or boost_sections else self.k
        
        if filter:
            docs = self.vector_store.similarity_search(query, k=k_candidates, filter=filter)
        else:
            # Try new API first (invoke), then fallback to old API
            if hasattr(self.retriever, 'invoke'):
                docs = self.retriever.invoke(query)
            elif hasattr(self.retriever, 'get_relevant_documents'):
                docs = self.retriever.get_relevant_documents(query)
            else:
                # Last resort: try _get_relevant_documents
                docs = self.retriever._get_relevant_documents(query)
        
        # Filter out unwanted sections
        if exclude_sections:
            docs = [d for d in docs if d.metadata.get('section') not in exclude_sections]
        
        # Boost priority sections (reorder by section priority + similarity)
        if boost_sections:
            priority_docs = [d for d in docs if d.metadata.get('section') in boost_sections]
            other_docs = [d for d in docs if d.metadata.get('section') not in boost_sections]
            docs = priority_docs + other_docs
        
        # Return top k after filtering
        return docs[:self.k]
    
    def retrieve_with_scores(
        self,
        query: str,
        filter: Optional[dict] = None
    ) -> List[tuple]:
        """
        Retrieve documents with similarity scores.
        
        Returns:
            List of (Document, score) tuples
        """
        if filter:
            return self.vector_store.similarity_search_with_score(
                query,
                k=self.k,
                filter=filter
            )
        else:
            docs = self.retriever.get_relevant_documents(query)
            # Get scores if available
            docs_with_scores = self.vector_store.similarity_search_with_score(
                query,
                k=self.k
            )
            return docs_with_scores


class HybridRetriever:
    """Hybrid retriever combining dense and BM25 retrieval."""
    
    def __init__(
        self,
        vector_store: VS,
        documents: List[Document],
        k: int = 5,
        dense_weight: float = 0.5
    ):
        """
        Initialize hybrid retriever.
        
        Args:
            vector_store: VectorStore instance
            documents: List of documents for BM25
            k: Number of documents to retrieve
            dense_weight: Weight for dense retrieval (BM25 gets 1 - dense_weight)
        """
        self.vector_store = vector_store
        self.k = k
        self.dense_weight = dense_weight
        
        # Create dense retriever
        self.dense_retriever = vector_store.get_retriever(k=k)
        
        # Create BM25 retriever
        self.bm25_retriever = BM25Retriever.from_documents(documents)
        self.bm25_retriever.k = k
        
        # Create ensemble retriever
        if EnsembleRetriever is not None:
            self.ensemble_retriever = EnsembleRetriever(
                retrievers=[self.dense_retriever, self.bm25_retriever],
                weights=[dense_weight, 1 - dense_weight]
            )
        else:
            # Fallback: manual ensemble
            self.ensemble_retriever = None
    
    def retrieve(self, query: str, filter: Optional[dict] = None) -> List[Document]:
        """
        Retrieve documents using hybrid retrieval.
        
        Args:
            query: Query text
            filter: Optional metadata filter (applied to dense retrieval)
            
        Returns:
            List of Document objects
        """
        if filter:
            # Apply filter to dense retrieval only
            dense_docs = self.vector_store.similarity_search(
                query,
                k=self.k,
                filter=filter
            )
            bm25_docs = self.bm25_retriever.get_relevant_documents(query)
            
            # Combine and deduplicate
            seen_ids = set()
            combined = []
            for doc in dense_docs + bm25_docs:
                doc_id = doc.metadata.get("chunk_id", id(doc))
                if doc_id not in seen_ids:
                    seen_ids.add(doc_id)
                    combined.append(doc)
            
            return combined[:self.k]
        else:
            if self.ensemble_retriever is not None:
                return self.ensemble_retriever.get_relevant_documents(query)
            else:
                # Manual ensemble fallback
                dense_docs = self.dense_retriever.get_relevant_documents(query)
                bm25_docs = self.bm25_retriever.get_relevant_documents(query)
                # Combine and deduplicate
                seen_ids = set()
                combined = []
                for doc in dense_docs + bm25_docs:
                    doc_id = doc.metadata.get("chunk_id", id(doc))
                    if doc_id not in seen_ids:
                        seen_ids.add(doc_id)
                        combined.append(doc)
                return combined[:self.k]
    
    def retrieve_with_scores(
        self,
        query: str,
        filter: Optional[dict] = None
    ) -> List[tuple]:
        """
        Retrieve with scores (approximate for hybrid).
        
        Returns:
            List of (Document, score) tuples
        """
        docs = self.retrieve(query, filter)
        # For hybrid, we don't have exact scores, so return with placeholder
        return [(doc, 0.5) for doc in docs]


class PerSubQuestionRetriever:
    """Retriever that retrieves per sub-question with section boosting."""
    
    def __init__(
        self,
        base_retriever,
        section_boosting: bool = True
    ):
        """
        Initialize per-sub-question retriever.
        
        Args:
            base_retriever: BaseRetriever or HybridRetriever instance
            section_boosting: Whether to apply section-aware boosting
        """
        self.base_retriever = base_retriever
        self.section_boosting = section_boosting
    
    def retrieve_for_subquestion(
        self,
        sub_question: str,
        expected_evidence_type: Optional[str] = None,
        k: int = 5
    ) -> List[Document]:
        """
        Retrieve documents for a sub-question.
        
        Args:
            sub_question: Sub-question text
            expected_evidence_type: Expected section type (e.g., "limitations section")
            k: Number of documents to retrieve
            
        Returns:
            List of Document objects
        """
        # Build filter if section boosting is enabled
        filter_dict = None
        if self.section_boosting and expected_evidence_type:
            # Map evidence types to section names
            section_map = {
                "limitations section": ["Limitations", "Discussion", "Future Work"],
                "methodology section": ["Methods", "Methodology", "Experimental Setup"],
                "results section": ["Results", "Experimental Results"],
                "contributions": ["Abstract", "Introduction"],
                "abstract intro": ["Abstract", "Introduction"]
            }
            
            # Check if we should filter by section
            for key, sections in section_map.items():
                if key.lower() in expected_evidence_type.lower():
                    filter_dict = {"section": {"$in": sections}}
                    break
        
        # Retrieve with or without filter
        if filter_dict:
            # Try filtered retrieval first
            docs = self.base_retriever.retrieve(sub_question, filter=filter_dict)
            # If not enough results, fall back to unfiltered
            if len(docs) < k:
                additional = self.base_retriever.retrieve(sub_question, filter=None)
                # Combine and deduplicate
                seen = {doc.metadata.get("chunk_id") for doc in docs}
                for doc in additional:
                    if doc.metadata.get("chunk_id") not in seen:
                        docs.append(doc)
                        seen.add(doc.metadata.get("chunk_id"))
                        if len(docs) >= k:
                            break
            return docs[:k]
        else:
            return self.base_retriever.retrieve(sub_question, filter=None)[:k]

