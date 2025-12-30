"""LLM-based query decomposition using Self-Ask/Least-to-Most format."""

from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from typing import List, Optional
from .dimensions import AcademicDimension, get_dimension_for_keyword, get_expected_evidence_type, DIMENSION_DESCRIPTIONS
from ..utils.llm_factory import create_llm, create_llm_from_config


class SubQuestion(BaseModel):
    """Sub-question with dimension and metadata (Self-Ask/Least-to-Most format)."""
    dimension: str = Field(description="Academic dimension label (Contributions, Methodology, Results, Limitations, etc.)")
    sub_question: str = Field(description="Decomposed sub-question")
    expected_evidence_type: str = Field(description="Expected location (e.g., 'limitations section', 'abstract intro', 'experiment table')")
    stop_condition: str = Field(description="What to return if not found (e.g., 'Not stated in paper', 'No evidence found')")
    order: int = Field(description="Sequential order for solving (later sub-questions can reference earlier answers)")
    preferred_sections: Optional[List[str]] = Field(default=None, description="Sections to prioritize")
    exclude_sections: Optional[List[str]] = Field(default=None, description="Sections to avoid")


class QueryDecomposition(BaseModel):
    """Complete query decomposition."""
    sub_questions: List[SubQuestion] = Field(description="List of sub-questions with dimensions")


class QueryPlanner:
    """LLM-based query decomposition planner."""
    
    def __init__(
        self,
        llm_model: str = "gpt-4",
        temperature: float = 0.0,
        use_fallback: bool = True,
        provider: str = "openai",
        config: Optional[dict] = None
    ):
        """
        Initialize query planner.
        
        Args:
            llm_model: LLM model name
            temperature: Temperature for generation
            use_fallback: Whether to use rule-based fallback
            provider: LLM provider ("openai" or "ollama")
            config: Optional config dict (if provided, overrides other params)
        """
        if config:
            self.llm = create_llm_from_config(config, llm_type="decomposition")
        else:
            self.llm = create_llm(provider=provider, model=llm_model, temperature=temperature)
        self.parser = PydanticOutputParser(pydantic_object=QueryDecomposition)
        self.use_fallback = use_fallback
    
    def decompose(self, query: str) -> List[SubQuestion]:
        """
        Decompose query into sub-questions.
        
        Args:
            query: User query
            
        Returns:
            List of SubQuestion objects
        """
        try:
            return self._llm_decompose(query)
        except Exception as e:
            if self.use_fallback:
                print(f"LLM decomposition failed: {e}, using fallback")
                return self._rule_based_decompose(query)
            else:
                raise
    
    def _llm_decompose(self, query: str) -> List[SubQuestion]:
        """Decompose using LLM (Self-Ask/Least-to-Most format)."""
        
        # Build prompt with format instructions
        format_instructions = self.parser.get_format_instructions()
        
        prompt = f"""You are an expert at decomposing academic paper questions into structured sub-questions.

Decompose the following question into sub-questions following the Self-Ask/Least-to-Most format.
Each sub-question should be tagged with an academic dimension and include expected evidence type and stop conditions.

Available dimensions:
{chr(10).join(f"- {dim.value}: {DIMENSION_DESCRIPTIONS.get(dim, '')}" for dim in AcademicDimension)}

Question: {query}

Instructions:
1. Break the question into ordered sub-problems (if multi-part)
2. For each sub-question, specify:
   - dimension: Which academic dimension it relates to
   - sub_question: The decomposed question
   - expected_evidence_type: Where to look (e.g., "limitations section", "abstract intro", "experiment table")
   - stop_condition: What to return if not found (e.g., "Not stated in paper")
   - order: Sequential order (1, 2, 3...) - later questions can reference earlier answers

If the question is single-part, return one sub-question.

{format_instructions}

Decompose the question:"""
        
        # Get response - use invoke for latest LangChain API
        response_obj = self.llm.invoke(prompt)
        response = response_obj.content if hasattr(response_obj, 'content') else str(response_obj)
        
        # Parse response
        parsed = self.parser.parse(response)
        
        # Add section hints based on dimension
        DIMENSION_SECTION_MAP = {
            'Methodology': ['Method', 'Methods', 'Methodology', 'Approach', 'Model', 'Architecture'],
            'Results': ['Results', 'Evaluation', 'Experiments', 'Analysis'],
            'Problem and Motivation': ['Introduction', 'Abstract', 'Background'],
            'Experimental Setup': ['Experiments', 'Experimental Setup', 'Evaluation'],
            'Limitations': ['Limitations', 'Discussion', 'Conclusion'],
            'Future Work': ['Future Work', 'Conclusion', 'Discussion'],
            'Related Work': ['Related Work', 'Background'],
        }
        
        for sq in parsed.sub_questions:
            sq.preferred_sections = DIMENSION_SECTION_MAP.get(sq.dimension, [])
            sq.exclude_sections = ['References', 'Appendix', 'Acknowledgments']
        
        return parsed.sub_questions
    
    def _rule_based_decompose(self, query: str) -> List[SubQuestion]:
        """Rule-based fallback decomposition."""
        from .dimensions import get_dimension_for_keyword, get_expected_evidence_type
        
        # Check for keywords that indicate multi-part questions
        query_lower = query.lower()
        
        # Keywords that suggest decomposition
        split_keywords = ["and", "plus", "also", "compare", "both", "as well as"]
        
        # Check if query contains split keywords
        needs_split = any(keyword in query_lower for keyword in split_keywords)
        
        if not needs_split:
            # Single question - determine dimension
            dimension = get_dimension_for_keyword(query)
            expected_evidence = get_expected_evidence_type(dimension)
            
            return [SubQuestion(
                dimension=dimension.value,
                sub_question=query,
                expected_evidence_type=expected_evidence,
                stop_condition="Not stated in paper",
                order=1
            )]
        
        # Multi-part: split by keywords
        sub_questions = []
        order = 1
        
        # Simple splitting by "and" or "compare"
        if " and " in query_lower:
            parts = query.split(" and ")
        elif " compare " in query_lower or " comparison " in query_lower:
            # Comparison question - create sub-questions for each side
            if " vs " in query_lower or " versus " in query_lower:
                parts = query.replace(" vs ", " vs ").replace(" versus ", " vs ").split(" vs ")
            else:
                parts = [query]  # Can't split, treat as single
        else:
            parts = [query]
        
        for part in parts:
            part = part.strip()
            if not part:
                continue
            
            dimension = get_dimension_for_keyword(part)
            expected_evidence = get_expected_evidence_type(dimension)
            
            sub_questions.append(SubQuestion(
                dimension=dimension.value,
                sub_question=part,
                expected_evidence_type=expected_evidence,
                stop_condition="Not stated in paper",
                order=order
            ))
            order += 1
        
        return sub_questions if sub_questions else [
            SubQuestion(
                dimension="General",
                sub_question=query,
                expected_evidence_type="any section",
                stop_condition="Not stated in paper",
                order=1
            )
        ]

