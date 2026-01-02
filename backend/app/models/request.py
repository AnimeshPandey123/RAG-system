"""Request/Response Pydantic models."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class QuestionRequest(BaseModel):
    """Question request model."""
    question: str
    method: Optional[str] = "B0 - Standard RAG"


class QuestionResponse(BaseModel):
    """Question response model."""
    answer: str
    citations: Optional[List[Dict[str, Any]]] = None
    sub_questions: Optional[List[str]] = None
    sub_question_details: Optional[List[Dict[str, Any]]] = None  # Sub-questions with answers
    execution_trace: Optional[List[Dict[str, Any]]] = None
    method: str
    timestamp: str

