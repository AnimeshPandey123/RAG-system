"""Executable Decomposition Generator for Sequential Sub-Question Answering.

This module implements the core MVP contribution: treating decomposition as an
executable plan rather than parallel summaries.

Implements:
- B2: Executable Decomposition (sequential with state passing)
- B2-NoState: Sequential without state (ablation)
"""

from typing import List, Dict, Optional
from langchain_core.documents import Document
from .prompts import (
    EXECUTABLE_STEP_PROMPT,
    EXECUTABLE_SYNTHESIS_PROMPT,
    SEQUENTIAL_NO_STATE_PROMPT,
    INSUFFICIENCY_CHECK_PROMPT,
    RETRY_REPHRASE_PROMPT,
    MULTI_SECTION_CHECK,
    STOP_CONDITIONS
)
from ..utils.llm_factory import create_llm, create_llm_from_config
import re
import os


class ExecutableDecompositionGenerator:
    """Generate answers with executable decomposition (Least-to-Most style).
    
    Key innovation: Sub-questions are executed sequentially with state passing,
    not answered independently.
    """
    
    def __init__(
        self,
        retriever,
        llm_model: str = "gpt-4",
        temperature: float = 0.0,
        use_state_passing: bool = True,
        enable_retry: bool = False,
        provider: str = "openai",
        config: Optional[dict] = None
    ):
        """Initialize executable decomposition generator.
        
        Args:
            retriever: Retriever instance (BaseRetriever or PerSubQuestionRetriever)
            llm_model: LLM model name
            temperature: Temperature for generation
            use_state_passing: If True, uses B2 (state passing). If False, uses B2-NoState
            enable_retry: If True, enables one-step retry on insufficient answers
            provider: LLM provider ("openai" or "ollama")
            config: Optional config dict (if provided, overrides other params)
        """
        self.retriever = retriever
        self.use_state_passing = use_state_passing
        self.enable_retry = enable_retry
        
        if config:
            self.llm = create_llm_from_config(config, llm_type="generation")
        else:
            self.llm = create_llm(provider=provider, model=llm_model, temperature=temperature)
    
    def generate(
        self,
        question: str,
        sub_questions: List[Dict],
        question_type: Optional[str] = None
    ) -> Dict:
        """Generate answer with executable decomposition.
        
        Args:
            question: Original question
            sub_questions: List of sub-question dicts with 'sub_question', 'dimension',
                          'expected_evidence_type', 'stop_condition', 'order'
            question_type: Question type ("factual", "structured", "argumentative")
            
        Returns:
            Dict with:
                - answer: Final synthesized answer
                - execution_trace: List of sub-question answers with metadata
                - sources: All retrieved documents
                - metadata: Execution metadata (compositionality info, etc.)
        """
        # Sort sub-questions by order
        ordered_sub_questions = sorted(sub_questions, key=lambda sq: sq.get('order', 0))
        
        # Execute sequentially
        execution_trace = []
        all_sources = []
        execution_state = []
        
        for i, sub_q in enumerate(ordered_sub_questions):
            sub_question_text = sub_q.get('sub_question', '')
            dimension = sub_q.get('dimension', 'General')
            expected_evidence = sub_q.get('expected_evidence_type', 'any section')
            stop_condition = sub_q.get('stop_condition', STOP_CONDITIONS.get(dimension, 'Not stated in paper'))
            
            # Retrieve for this sub-question
            if hasattr(self.retriever, 'retrieve_for_subquestion'):
                docs = self.retriever.retrieve_for_subquestion(
                    sub_question_text,
                    expected_evidence,
                    k=5
                )
            else:
                docs = self.retriever.retrieve(sub_question_text, k=5)
            
            all_sources.extend(docs)
            
            # DEBUG: Print retrieved chunks
            if os.environ.get('RAG_DEBUG'):
                print(f"\n[DEBUG] Retrieved chunks for sub-Q {i+1}: {sub_question_text}")
                for idx, doc in enumerate(docs[:3]):
                    print(f"  {idx+1}. Page {doc.metadata.get('page')}, "
                          f"Section: {doc.metadata.get('section', 'Unknown')}")
            
            # Generate answer (with or without state passing)
            if self.use_state_passing:
                answer = self._answer_with_state(
                    sub_question_text,
                    docs,
                    execution_state,
                    expected_evidence,
                    stop_condition
                )
            else:
                answer = self._answer_without_state(
                    sub_question_text,
                    docs,
                    expected_evidence,
                    stop_condition
                )
            
            # Optional: Check insufficiency and retry
            if self.enable_retry and self._is_insufficient(answer):
                if os.environ.get('RAG_DEBUG'):
                    print(f"[DEBUG] Answer insufficient, attempting retry...")
                
                # Rephrase and retry
                rephrased = self._rephrase_question(sub_question_text, answer)
                if hasattr(self.retriever, 'retrieve_for_subquestion'):
                    docs_retry = self.retriever.retrieve_for_subquestion(rephrased, expected_evidence, k=5)
                else:
                    docs_retry = self.retriever.retrieve(rephrased, k=5)
                
                if self.use_state_passing:
                    answer = self._answer_with_state(
                        sub_question_text,
                        docs_retry,
                        execution_state,
                        expected_evidence,
                        stop_condition
                    )
                else:
                    answer = self._answer_without_state(
                        sub_question_text,
                        docs_retry,
                        expected_evidence,
                        stop_condition
                    )
                
                all_sources.extend(docs_retry)
            
            # Update execution state
            step_result = {
                'sub_question': sub_question_text,
                'dimension': dimension,
                'answer': answer,
                'sources': docs,
                'order': sub_q.get('order', i)
            }
            
            execution_trace.append(step_result)
            execution_state.append({
                'sub_question': sub_question_text,
                'answer': answer
            })
        
        # Final synthesis
        final_answer = self._synthesize_final(
            question,
            execution_trace,
            question_type
        )
        
        # Compute metadata
        metadata = self._compute_metadata(execution_trace, final_answer)
        
        return {
            'answer': final_answer,
            'execution_trace': execution_trace,
            'sources': all_sources,
            'metadata': metadata,
            'system_variant': 'B2' if self.use_state_passing else 'B2-NoState'
        }
    
    def _answer_with_state(
        self,
        sub_question: str,
        docs: List[Document],
        execution_state: List[Dict],
        expected_evidence: str,
        stop_condition: str
    ) -> str:
        """Answer sub-question with access to previous answers (B2)."""
        # Build previous context
        previous_context = self._build_previous_context(execution_state)
        
        # Build current context
        context = self._build_context(docs)
        
        # Format prompt
        prompt = EXECUTABLE_STEP_PROMPT.format(
            previous_context=previous_context,
            context=context,
            sub_question=sub_question,
            expected_evidence_type=expected_evidence,
            stop_condition=stop_condition
        )
        
        # Generate answer
        response_obj = self.llm.invoke(prompt)
        answer = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        return answer.strip()
    
    def _answer_without_state(
        self,
        sub_question: str,
        docs: List[Document],
        expected_evidence: str,
        stop_condition: str
    ) -> str:
        """Answer sub-question without previous context (B2-NoState)."""
        # Build context
        context = self._build_context(docs)
        
        # Format prompt (no previous context)
        prompt = SEQUENTIAL_NO_STATE_PROMPT.format(
            context=context,
            sub_question=sub_question,
            expected_evidence_type=expected_evidence,
            stop_condition=stop_condition
        )
        
        # Generate answer
        response_obj = self.llm.invoke(prompt)
        answer = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        return answer.strip()
    
    def _build_previous_context(self, execution_state: List[Dict]) -> str:
        """Build previous context string from execution state."""
        if not execution_state:
            return "(No previous sub-questions yet)"
        
        context_parts = []
        for i, step in enumerate(execution_state, 1):
            context_parts.append(
                f"Sub-question {i}: {step['sub_question']}\n"
                f"Answer {i}: {step['answer']}"
            )
        
        return "\n\n".join(context_parts)
    
    def _build_context(self, docs: List[Document]) -> str:
        """Build context string from documents."""
        context_parts = []
        for doc in docs:
            page = doc.metadata.get("page", "?")
            section = doc.metadata.get("section", "Unknown")
            context_parts.append(
                f"[Page {page}, Section {section}]\n{doc.page_content}"
            )
        return "\n\n---\n\n".join(context_parts)
    
    def _synthesize_final(
        self,
        question: str,
        execution_trace: List[Dict],
        question_type: Optional[str]
    ) -> str:
        """Synthesize final answer from execution trace."""
        # Build execution trace string
        trace_parts = []
        for i, step in enumerate(execution_trace, 1):
            trace_parts.append(
                f"## Step {i}: {step['dimension']}\n"
                f"Sub-question: {step['sub_question']}\n"
                f"Answer: {step['answer']}"
            )
        
        execution_trace_str = "\n\n".join(trace_parts)
        
        # Base synthesis prompt
        prompt = EXECUTABLE_SYNTHESIS_PROMPT.format(
            question=question,
            execution_trace=execution_trace_str
        )
        
        # Add multi-section check for argumentative questions
        if question_type == "argumentative":
            prompt = prompt.rstrip() + "\n" + MULTI_SECTION_CHECK + "\n\nFinal answer:"
        
        # Generate synthesis
        response_obj = self.llm.invoke(prompt)
        final_answer = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        return final_answer.strip()
    
    def _is_insufficient(self, answer: str) -> bool:
        """Check if answer is insufficient (for retry logic)."""
        # Simple heuristic: check for "not stated", "not found", "insufficient"
        insufficient_patterns = [
            "not stated",
            "not found",
            "insufficient",
            "does not contain",
            "not provided",
            "not mentioned"
        ]
        
        answer_lower = answer.lower()
        return any(pattern in answer_lower for pattern in insufficient_patterns)
    
    def _rephrase_question(self, sub_question: str, initial_answer: str) -> str:
        """Rephrase sub-question for retry."""
        prompt = RETRY_REPHRASE_PROMPT.format(
            sub_question=sub_question,
            initial_answer=initial_answer
        )
        
        response_obj = self.llm.invoke(prompt)
        rephrased = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        return rephrased.strip()
    
    def _compute_metadata(self, execution_trace: List[Dict], final_answer: str) -> Dict:
        """Compute metadata about execution."""
        # Count citations
        citation_pattern = r'\[Page\s+(\d+)(?:,\s*Section\s+([^\]]+))?\]'
        citations = re.findall(citation_pattern, final_answer, re.IGNORECASE)
        
        # Count distinct sections
        sections = set()
        for page, section in citations:
            if section:
                sections.add(section.strip())
        
        # Check for compositionality indicators
        sub_answers_sufficient = all(
            not self._is_insufficient(step['answer'])
            for step in execution_trace
        )
        final_sufficient = not self._is_insufficient(final_answer)
        
        return {
            'num_steps': len(execution_trace),
            'num_citations': len(citations),
            'num_distinct_sections': len(sections),
            'sub_answers_sufficient': sub_answers_sufficient,
            'final_sufficient': final_sufficient,
            'potential_compositionality_gap': sub_answers_sufficient and not final_sufficient
        }


class SequentialExecutor:
    """Simple wrapper for backward compatibility with existing code."""
    
    def __init__(self, generator: ExecutableDecompositionGenerator):
        """Initialize with generator instance."""
        self.generator = generator
    
    def execute(
        self,
        question: str,
        sub_questions: List[Dict],
        question_type: Optional[str] = None
    ) -> Dict:
        """Execute sub-questions sequentially."""
        return self.generator.generate(question, sub_questions, question_type)


