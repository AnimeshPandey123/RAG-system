"""Chat-related Pydantic models."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class Citation(BaseModel):
    """Citation model."""
    text: str
    page: Optional[int] = None
    section: Optional[str] = None


class Message(BaseModel):
    """Message model."""
    question: str
    answer: str
    timestamp: str
    method: str
    citations: Optional[List[Citation]] = None
    sub_questions: Optional[List[str]] = None
    sub_question_details: Optional[List[Dict[str, Any]]] = None  # Sub-questions with answers
    execution_trace: Optional[List[Dict[str, Any]]] = None


class Chat(BaseModel):
    """Chat model."""
    id: str
    title: str
    method: str
    pdf_name: Optional[str] = None
    collection_name: Optional[str] = None
    created_at: str
    last_updated: str
    messages: List[Message] = Field(default_factory=list)


class ChatCreate(BaseModel):
    """Chat creation request."""
    method: str = Field(default="B0 - Standard RAG")
    pdf_name: Optional[str] = None
    collection_name: Optional[str] = None


class ChatList(BaseModel):
    """List of chats."""
    chats: List[Chat]
    total: int

