"""Chat management service."""

import json
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from backend.app.database import get_connection
from backend.app.models.chat import Chat, Message


def create_chat(method: str, pdf_name: Optional[str] = None, collection_name: Optional[str] = None) -> Chat:
    """Create a new chat session."""
    chat_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    chat = Chat(
        id=chat_id,
        title=f"New Chat - {method}",
        method=method,
        pdf_name=pdf_name,
        collection_name=collection_name,
        created_at=timestamp,
        last_updated=timestamp,
        messages=[]
    )
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get max order_index
    cursor.execute("SELECT MAX(order_index) FROM chats")
    max_index = cursor.fetchone()[0]
    order_index = 0 if max_index is None else max_index + 1
    
    cursor.execute("""
        INSERT INTO chats (id, title, method, pdf_name, collection_name, created_at, last_updated, order_index)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (chat.id, chat.title, chat.method, chat.pdf_name, chat.collection_name, 
          chat.created_at, chat.last_updated, order_index))
    
    conn.commit()
    conn.close()
    
    return chat


def get_chat(chat_id: str) -> Optional[Chat]:
    """Get a chat by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Explicitly select columns to avoid ordering issues
    cursor.execute("""
        SELECT id, title, method, pdf_name, collection_name, 
               created_at, last_updated, order_index 
        FROM chats WHERE id = ?
    """, (chat_id,))
    chat_row = cursor.fetchone()
    
    if not chat_row:
        conn.close()
        return None
    
    # Unpack explicitly
    (row_id, title, method, pdf_name, collection_name, 
     created_at, last_updated, order_index) = chat_row
    
    # Convert to string if needed (handle legacy data)
    created_at = str(created_at) if created_at is not None else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    last_updated = str(last_updated) if last_updated is not None else created_at
    
    # Validate collection_name - must start with 'chat_' or be None/empty
    if collection_name:
        collection_name = collection_name.strip()
        # If it looks like a timestamp or invalid format, set to None
        if not collection_name.startswith('chat_') or (' ' in collection_name and ':' in collection_name and not collection_name.startswith('chat_')):
            print(f"Warning: Invalid collection_name '{collection_name}' for chat {row_id}, setting to None")
            collection_name = None
    else:
        collection_name = None
    
    # Load messages
    cursor.execute("SELECT * FROM messages WHERE chat_id = ? ORDER BY id", (chat_id,))
    message_rows = cursor.fetchall()
    
    messages = []
    for msg_row in message_rows:
        # Handle both old schema (9 columns) and new schema (10 columns with sub_question_details)
        # Column order: id, chat_id, question, answer, timestamp, method, citations, sub_questions, execution_trace, sub_question_details
        if len(msg_row) >= 10:
            (msg_id, msg_chat_id, question, answer, timestamp, 
             msg_method, citations, sub_questions, execution_trace, sub_question_details) = msg_row
        else:
            (msg_id, msg_chat_id, question, answer, timestamp, 
             msg_method, citations, sub_questions, execution_trace) = msg_row
            sub_question_details = None
        
        message = Message(
            question=question,
            answer=answer,
            timestamp=timestamp,
            method=msg_method
        )
        
        if citations:
            try:
                message.citations = json.loads(citations)
            except json.JSONDecodeError:
                message.citations = None
        if sub_questions:
            try:
                message.sub_questions = json.loads(sub_questions)
            except json.JSONDecodeError:
                message.sub_questions = None
        if sub_question_details:
            try:
                parsed_details = json.loads(sub_question_details)
                print(f"DEBUG: Loaded sub_question_details from DB: {len(parsed_details) if isinstance(parsed_details, list) else 'not a list'} items")
                message.sub_question_details = parsed_details
            except json.JSONDecodeError as e:
                print(f"DEBUG: Error parsing sub_question_details: {e}")
                message.sub_question_details = None
        else:
            print(f"DEBUG: No sub_question_details in database for message {msg_id}")
        if execution_trace:
            try:
                message.execution_trace = json.loads(execution_trace)
            except json.JSONDecodeError:
                message.execution_trace = None
        
        messages.append(message)
    
    conn.close()
    
    return Chat(
        id=row_id,
        title=title,
        method=method,
        pdf_name=pdf_name,
        collection_name=collection_name,
        created_at=created_at,
        last_updated=last_updated,
        messages=messages
    )


def list_chats() -> List[Chat]:
    """List all chats."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM chats ORDER BY order_index DESC")
    chat_ids = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    
    chats = []
    for chat_id in chat_ids:
        chat = get_chat(chat_id)
        if chat:
            chats.append(chat)
    
    return chats


def delete_chat(chat_id: str) -> bool:
    """Delete a chat."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
    cursor.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
    
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted


def add_message(chat_id: str, message: Message) -> bool:
    """Add a message to a chat."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Convert Pydantic models to dicts for JSON serialization
    if message.citations:
        citation_dicts = []
        for c in message.citations:
            if hasattr(c, 'model_dump'):
                # Pydantic v2
                citation_dicts.append(c.model_dump())
            elif hasattr(c, 'dict'):
                # Pydantic v1
                citation_dicts.append(c.dict())
            elif isinstance(c, dict):
                # Already a dict
                citation_dicts.append(c)
            else:
                # Fallback: convert to dict
                citation_dicts.append(dict(c))
        citations = json.dumps(citation_dicts)
    else:
        citations = None
    
    sub_questions = json.dumps(message.sub_questions) if message.sub_questions else None
    sub_question_details = json.dumps(message.sub_question_details) if message.sub_question_details else None
    execution_trace = json.dumps(message.execution_trace) if message.execution_trace else None
    
    print(f"DEBUG: Saving message - sub_question_details is None: {sub_question_details is None}, length if exists: {len(sub_question_details) if sub_question_details else 0}")
    
    cursor.execute("""
        INSERT INTO messages (chat_id, question, answer, timestamp, method, citations, sub_questions, sub_question_details, execution_trace)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (chat_id, message.question, message.answer, message.timestamp, message.method,
          citations, sub_questions, sub_question_details, execution_trace))
    
    print(f"DEBUG: Message inserted with rowid: {cursor.lastrowid}")
    
    # Update chat title and timestamp
    cursor.execute("SELECT COUNT(*) FROM messages WHERE chat_id = ?", (chat_id,))
    message_count = cursor.fetchone()[0]
    
    if message_count == 1:
        # Update title based on first message
        title = message.question[:50] + "..." if len(message.question) > 50 else message.question
        cursor.execute("UPDATE chats SET title = ?, last_updated = ? WHERE id = ?",
                      (title, message.timestamp, chat_id))
    else:
        cursor.execute("UPDATE chats SET last_updated = ? WHERE id = ?",
                      (message.timestamp, chat_id))
    
    conn.commit()
    conn.close()
    
    return True


def update_chat_collection(chat_id: str, collection_name: str, pdf_name: str) -> bool:
    """Update chat's collection name and PDF name."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE chats SET collection_name = ?, pdf_name = ? WHERE id = ?
    """, (collection_name, pdf_name, chat_id))
    
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return updated

