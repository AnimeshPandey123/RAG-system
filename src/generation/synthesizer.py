"""Answer generation with citation-aware prompts and conflict resolution."""

from typing import List, Dict, Optional
from .prompts import CITATION_PROMPT, BASELINE_RAG_PROMPT
from ..utils.llm_factory import create_llm, create_llm_from_config
import re
import os

# LangChain imports - latest version
from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate

# Import chains - try latest API first
try:
    from langchain.chains import create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain
    NEW_API_AVAILABLE = True
except ImportError:
    NEW_API_AVAILABLE = False
    try:
        from langchain.chains import RetrievalQA
    except ImportError:
        RetrievalQA = None


class BaselineGenerator:
    """Baseline RAG generator with citation-aware prompts."""
    
    def __init__(
        self,
        retriever,
        llm_model: str = "gpt-4",
        temperature: float = 0.0,
        provider: str = "openai",
        config: Optional[dict] = None
    ):
        """
        Initialize baseline generator.
        
        Args:
            retriever: LangChain retriever
            llm_model: LLM model name
            temperature: Temperature for generation
            provider: LLM provider ("openai" or "ollama")
            config: Optional config dict (if provided, overrides other params)
        """
        self.retriever = retriever
        if config:
            self.llm = create_llm_from_config(config, llm_type="generation")
        else:
            self.llm = create_llm(provider=provider, model=llm_model, temperature=temperature)
        
        # Create prompt template
        prompt = PromptTemplate(
            template=CITATION_PROMPT,
            input_variables=["context", "question"]
        )
        
        # Create QA chain - latest LangChain API (0.3+)
        try:
            # New API (LangChain 0.3+)
            from langchain.chains import create_retrieval_chain
            from langchain.chains.combine_documents import create_stuff_documents_chain
            
            document_chain = create_stuff_documents_chain(self.llm, prompt)
            self.qa_chain = create_retrieval_chain(retriever, document_chain)
            self.use_new_api = True
        except (ImportError, AttributeError):
            # Fallback to old API for compatibility
            try:
                self.qa_chain = RetrievalQA.from_chain_type(
                    llm=self.llm,
                    chain_type="stuff",
                    retriever=retriever,
                    chain_type_kwargs={"prompt": prompt},
                    return_source_documents=True
                )
                self.use_new_api = False
            except Exception:
                # If both fail, create a simple wrapper
                self.retriever = retriever
                self.llm_chain = self.llm
                self.prompt = prompt
                self.use_new_api = None
    
    def generate(
        self,
        question: str
    ) -> Dict:
        """
        Generate answer with citations.
        
        Args:
            question: User question
            
        Returns:
            Dict with 'answer', 'sources', 'citations'
        """
        try:
            if hasattr(self, 'use_new_api') and self.use_new_api:
                # New API (LangChain 0.3+)
                result = self.qa_chain.invoke({"input": question})
                answer = result.get("answer", "")
                # New API returns context as a list of documents
                source_docs = result.get("context", [])
                if not source_docs and "context" in result:
                    # Sometimes context is a string, convert to list
                    if isinstance(result["context"], str):
                        source_docs = [Document(page_content=result["context"])]
                
                # DEBUG: Print retrieved chunks for verification
                if os.environ.get('RAG_DEBUG'):
                    print("\n[DEBUG] Retrieved chunks:")
                    for i, doc in enumerate(source_docs[:5]):
                        print(f"  {i+1}. Page {doc.metadata.get('page')}, "
                              f"Section: {doc.metadata.get('section', 'Unknown')}, "
                              f"Chunk: {doc.metadata.get('chunk_id')}")
                        print(f"     Preview: {doc.page_content[:200]}...")
            elif hasattr(self, 'use_new_api') and self.use_new_api is False:
                # Old API
                result = self.qa_chain({"query": question})
                answer = result["result"]
                source_docs = result.get("source_documents", [])
            else:
                # Fallback: manual retrieval + generation
                # Use invoke() for newer LangChain API, fallback to get_relevant_documents for older versions
                if hasattr(self.retriever, 'invoke'):
                    docs = self.retriever.invoke(question)
                elif hasattr(self.retriever, 'get_relevant_documents'):
                    docs = self.retriever.get_relevant_documents(question)
                else:
                    # Try _get_relevant_documents as last resort
                    docs = self.retriever._get_relevant_documents(question)
                
                context = "\n\n".join([doc.page_content for doc in docs])
                formatted_prompt = self.prompt.format(context=context, question=question)
                response_obj = self.llm.invoke(formatted_prompt)
                answer = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
                source_docs = docs
        except Exception as e:
            # If chain fails, try manual retrieval
            print(f"Warning: Chain execution failed ({e}), using manual retrieval...")
            if hasattr(self.retriever, 'invoke'):
                docs = self.retriever.invoke(question)
            elif hasattr(self.retriever, 'get_relevant_documents'):
                docs = self.retriever.get_relevant_documents(question)
            else:
                docs = self.retriever._get_relevant_documents(question)
            
            context = "\n\n".join([doc.page_content for doc in docs])
            formatted_prompt = self.prompt.format(context=context, question=question)
            response_obj = self.llm.invoke(formatted_prompt)
            answer = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
            source_docs = docs
            answer = result.get("result", "")
            source_docs = result.get("source_documents", [])
        
        # Extract citations from answer
        citations = self._extract_citations(answer, source_docs)
        
        return {
            "answer": answer,
            "sources": source_docs,
            "citations": citations
        }
    
    def _extract_citations(self, answer: str, source_docs: List[Document]) -> List[Dict]:
        """Extract citations with fallback to source docs."""
        citations = []
        
        # Try to extract from answer text
        citation_pattern = r'\[Page\s+(\d+)(?:,\s*Section\s+([^\]]+))?\]'
        matches = list(re.finditer(citation_pattern, answer, re.IGNORECASE))
        
        if matches:
            # Citations found in answer
            for match in matches:
                page = int(match.group(1))
                section = match.group(2) if match.group(2) else None
                source_doc = next((d for d in source_docs 
                                 if d.metadata.get("page") == page), None)
                citations.append({
                    "page": page,
                    "section": section or (source_doc.metadata.get("section") if source_doc else "Unknown"),
                    "chunk_id": source_doc.metadata.get("chunk_id") if source_doc else None,
                    "text": match.group(0)
                })
        else:
            # FALLBACK: If no citations in answer, use source docs
            for doc in source_docs[:3]:  # Top 3 sources
                citations.append({
                    "page": doc.metadata.get("page"),
                    "section": doc.metadata.get("section", "Unknown"),
                    "chunk_id": doc.metadata.get("chunk_id"),
                    "text": f"[Page {doc.metadata.get('page')}, Section {doc.metadata.get('section', 'Unknown')}]"
                })
        
        return citations


class ConflictResolver:
    """Resolve conflicts in retrieved evidence."""
    
    # Precedence hierarchy: higher number = higher priority
    SECTION_PRECEDENCE = {
        "Results": 4,
        "Experimental Results": 4,
        "Methodology": 3,
        "Methods": 3,
        "Discussion": 3,
        "Body": 2,  # Generic body text
        "Abstract": 1,
        "Introduction": 1,
        "Related Work": 0
    }
    
    def __init__(self):
        """Initialize conflict resolver."""
        pass
    
    def detect_conflicts(
        self,
        documents: List[Document]
    ) -> List[Dict]:
        """
        Detect contradictory claims across documents.
        
        Args:
            documents: List of retrieved documents
            
        Returns:
            List of conflict dictionaries
        """
        conflicts = []
        
        # Simple heuristic: look for contradictory keywords
        # This is a simplified version - in practice, use LLM for better detection
        for i, doc1 in enumerate(documents):
            for j, doc2 in enumerate(documents[i+1:], start=i+1):
                if self._are_conflicting(doc1, doc2):
                    conflicts.append({
                        "doc1": doc1,
                        "doc2": doc2,
                        "type": "contradiction"
                    })
        
        return conflicts
    
    def _are_conflicting(self, doc1: Document, doc2: Document) -> bool:
        """Check if two documents contain conflicting information."""
        # Simplified conflict detection
        # In practice, use semantic similarity or LLM-based detection
        
        text1 = doc1.page_content.lower()
        text2 = doc2.page_content.lower()
        
        # Look for negation patterns
        negations = ["not", "however", "but", "although", "despite", "contrary"]
        has_negation = any(neg in text1 or neg in text2 for neg in negations)
        
        # Very simple: if both mention similar topics but one has negation
        # This is a heuristic - real implementation would be more sophisticated
        return False  # Simplified for now
    
    def resolve_conflicts(
        self,
        documents: List[Document],
        conflicts: List[Dict]
    ) -> tuple[List[Document], List[Dict]]:
        """
        Resolve conflicts using precedence hierarchy.
        
        Args:
            documents: List of documents
            conflicts: List of detected conflicts
            
        Returns:
            Tuple of (resolved documents, conflict notes)
        """
        if not conflicts:
            return documents, []
        
        # Track which documents are involved in conflicts
        conflict_doc_ids = set()
        for conflict in conflicts:
            conflict_doc_ids.add(id(conflict["doc1"]))
            conflict_doc_ids.add(id(conflict["doc2"]))
        
        resolved = []
        conflict_notes = []
        resolved_doc_ids = set()
        
        # First, add non-conflicting documents
        for doc in documents:
            if id(doc) not in conflict_doc_ids:
                resolved.append(doc)
                resolved_doc_ids.add(id(doc))
        
        # Then resolve conflicts
        for conflict in conflicts:
            doc1 = conflict["doc1"]
            doc2 = conflict["doc2"]
            
            # Get precedence
            section1 = doc1.metadata.get("section", "Body")
            section2 = doc2.metadata.get("section", "Body")
            
            prec1 = self.SECTION_PRECEDENCE.get(section1, 1)
            prec2 = self.SECTION_PRECEDENCE.get(section2, 1)
            
            if prec1 > prec2:
                # doc1 has higher precedence
                if id(doc1) not in resolved_doc_ids:
                    resolved.append(doc1)
                    resolved_doc_ids.add(id(doc1))
                conflict_notes.append({
                    "preferred": doc1,
                    "conflicting": doc2,
                    "note": f"The paper states [from {section1}, p{doc1.metadata.get('page')}] but also notes [from {section2}, p{doc2.metadata.get('page')}]."
                })
            elif prec2 > prec1:
                if id(doc2) not in resolved_doc_ids:
                    resolved.append(doc2)
                    resolved_doc_ids.add(id(doc2))
                conflict_notes.append({
                    "preferred": doc2,
                    "conflicting": doc1,
                    "note": f"The paper states [from {section2}, p{doc2.metadata.get('page')}] but also notes [from {section1}, p{doc1.metadata.get('page')}]."
                })
            else:
                # Same precedence - include both with note
                if id(doc1) not in resolved_doc_ids:
                    resolved.append(doc1)
                    resolved_doc_ids.add(id(doc1))
                if id(doc2) not in resolved_doc_ids:
                    resolved.append(doc2)
                    resolved_doc_ids.add(id(doc2))
                conflict_notes.append({
                    "preferred": None,
                    "conflicting": None,
                    "note": f"The paper states [p{doc1.metadata.get('page')}] but also notes [p{doc2.metadata.get('page')}]."
                })
        
        return resolved, conflict_notes


class ProvenanceAwareGenerator:
    """Generate answers with provenance-aware structure (POSTTEXT PAG)."""
    
    def __init__(
        self,
        retriever,
        llm_model: str = "gpt-4",
        temperature: float = 0.0,
        use_conflict_resolution: bool = True,
        provider: str = "openai",
        config: Optional[dict] = None
    ):
        """
        Initialize provenance-aware generator.
        
        Args:
            retriever: Retriever instance
            llm_model: LLM model name
            temperature: Temperature for generation
            use_conflict_resolution: Whether to use conflict resolution
            provider: LLM provider ("openai" or "ollama")
            config: Optional config dict (if provided, overrides other params)
        """
        self.retriever = retriever
        if config:
            self.llm = create_llm_from_config(config, llm_type="generation")
        else:
            self.llm = create_llm(provider=provider, model=llm_model, temperature=temperature)
        self.use_conflict_resolution = use_conflict_resolution
        self.conflict_resolver = ConflictResolver() if use_conflict_resolution else None
    
    def generate_structured(
        self,
        question: str,
        sub_questions: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Generate structured answer with claim → evidence → citation mapping.
        
        Args:
            question: Main question
            sub_questions: Optional list of sub-questions with dimensions
            
        Returns:
            Structured answer with provenance
        """
        if sub_questions:
            # Multi-part question - generate per sub-question
            return self._generate_multi_part(question, sub_questions)
        else:
            # Single question
            return self._generate_single(question)
    
    def _generate_single(self, question: str) -> Dict:
        """Generate answer for single question."""
        # Retrieve documents
        docs = self.retriever.retrieve(question)
        
        # DEBUG: Print retrieved chunks for verification
        if os.environ.get('RAG_DEBUG'):
            print("\n[DEBUG] Retrieved chunks for single question:")
            for i, doc in enumerate(docs[:5]):
                print(f"  {i+1}. Page {doc.metadata.get('page')}, "
                      f"Section: {doc.metadata.get('section', 'Unknown')}, "
                      f"Chunk: {doc.metadata.get('chunk_id')}")
                print(f"     Preview: {doc.page_content[:200]}...")
        
        # Resolve conflicts if enabled
        if self.use_conflict_resolution and self.conflict_resolver:
            conflicts = self.conflict_resolver.detect_conflicts(docs)
            resolved_result = self.conflict_resolver.resolve_conflicts(docs, conflicts)
            # Handle both return types: (docs, notes) tuple or just docs
            if isinstance(resolved_result, tuple):
                docs, conflict_notes = resolved_result
            else:
                docs = resolved_result
                conflict_notes = []
        else:
            conflict_notes = []
        
        # Build context
        context = self._build_context(docs)
        
        # Generate answer
        prompt = f"""Answer the following question about an academic paper using the provided context.

Context:
{context}

Question: {question}

Provide a structured answer with the following format for each claim:
- Claim: [factual statement]
- Evidence: "[supporting text from paper]"
- Citation: [Page X, Section Y]

If the answer is not in the context, state "Not found in paper."

Answer:"""
        
        # Use invoke for latest LangChain API
        response_obj = self.llm.invoke(prompt)
        response = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        # Parse structured answer
        structured = self._parse_structured_answer(response, docs)
        
        return {
            "answer": response,
            "structured": structured,
            "sources": docs,
            "conflict_notes": conflict_notes
        }
    
    def _generate_multi_part(
        self,
        question: str,
        sub_questions: List[Dict]
    ) -> Dict:
        """Generate answer for multi-part question."""
        all_docs = []
        dimension_answers = {}
        
        for sub_q in sub_questions:
            dimension = sub_q.get("dimension", "General")
            sub_question_text = sub_q.get("sub_question", question)
            expected_evidence = sub_q.get("expected_evidence_type")
            stop_condition = sub_q.get("stop_condition", "Not stated in paper")
            
            # Retrieve for this sub-question
            if hasattr(self.retriever, 'retrieve_for_subquestion'):
                docs = self.retriever.retrieve_for_subquestion(
                    sub_question_text,
                    expected_evidence,
                    k=5
                )
            else:
                docs = self.retriever.retrieve(sub_question_text, k=5)
            
            if not docs:
                dimension_answers[dimension] = {
                    "answer": stop_condition,
                    "claims": [],
                    "sources": []
                }
                continue
            
            # Resolve conflicts
            if self.use_conflict_resolution and self.conflict_resolver:
                conflicts = self.conflict_resolver.detect_conflicts(docs)
                resolved_result = self.conflict_resolver.resolve_conflicts(docs, conflicts)
                # Handle both return types: (docs, notes) tuple or just docs
                if isinstance(resolved_result, tuple):
                    docs, conflict_notes = resolved_result
                else:
                    docs = resolved_result
                    conflict_notes = []
            else:
                conflict_notes = []
            
            all_docs.extend(docs)
            
            # Generate answer for this dimension
            context = self._build_context(docs)
            prompt = f"""Answer the following sub-question about an academic paper.

Context:
{context}

Sub-question: {sub_question_text}

Provide structured answer:
- Claim: [factual statement]
- Evidence: "[supporting text from paper]"
- Citation: [Page X, Section Y]

If not found, state: "{stop_condition}"

Answer:"""
            
            # Use invoke for latest LangChain API
            response_obj = self.llm.invoke(prompt)
            response = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
            structured = self._parse_structured_answer(response, docs)
            
            dimension_answers[dimension] = {
                "answer": response,
                "structured": structured,
                "sources": docs,
                "conflict_notes": conflict_notes
            }
        
        # Combine into final answer
        final_answer = self._combine_dimension_answers(dimension_answers)
        
        return {
            "answer": final_answer,
            "dimensions": dimension_answers,
            "sources": all_docs
        }
    
    def _build_context(self, docs: List[Document]) -> str:
        """Build context string from documents."""
        context_parts = []
        for i, doc in enumerate(docs):
            page = doc.metadata.get("page", "?")
            section = doc.metadata.get("section", "Unknown")
            context_parts.append(
                f"[Page {page}, Section {section}]\n{doc.page_content}\n"
            )
        return "\n---\n".join(context_parts)
    
    def _parse_structured_answer(
        self,
        answer: str,
        docs: List[Document]
    ) -> List[Dict]:
        """Parse structured answer into claim-evidence-citation format."""
        structured = []
        
        # Simple parsing - look for Claim/Evidence/Citation patterns
        lines = answer.split('\n')
        current_claim = None
        current_evidence = None
        current_citation = None
        
        for line in lines:
            line = line.strip()
            if line.startswith("Claim:"):
                if current_claim:
                    structured.append({
                        "claim": current_claim,
                        "evidence": current_evidence,
                        "citation": current_citation
                    })
                current_claim = line.replace("Claim:", "").strip()
            elif line.startswith("Evidence:"):
                current_evidence = line.replace("Evidence:", "").strip().strip('"')
            elif line.startswith("Citation:"):
                current_citation = line.replace("Citation:", "").strip()
        
        # Add last claim
        if current_claim:
            structured.append({
                "claim": current_claim,
                "evidence": current_evidence,
                "citation": current_citation
            })
        
        return structured
    
    def _combine_dimension_answers(self, dimension_answers: Dict) -> str:
        """Synthesize dimension answers into a concise, well-organized final answer."""
        # Collect all dimension answers
        parts = []
        for dimension, data in dimension_answers.items():
            parts.append(f"## {dimension}\n{data['answer']}\n")
        
        combined_raw = "\n".join(parts)
        
        # Synthesis step: Transform verbose dimension answers into concise, organized response
        synthesis_prompt = f"""You are synthesizing multiple detailed answers about a research paper into ONE CONCISE answer.

STRICT CONSTRAINTS:
1. Maximum 300 words total
2. Remove ALL redundancy - if same info appears in multiple dimensions, state it ONCE
3. Combine related claims across dimensions naturally
4. Keep ONLY the most important 5-7 claims with citations [Page X, Section Y]
5. Use natural prose, NOT bullet lists for every detail
6. If dimension has "Not stated in paper", skip it entirely
7. Prioritize: Contributions > Methodology > Results > Others

Raw answers by dimension:
{combined_raw}

Synthesize into a concise, well-organized answer with key citations:"""
        
        # Use invoke for latest LangChain API
        response_obj = self.llm.invoke(synthesis_prompt)
        synthesized = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        return synthesized

