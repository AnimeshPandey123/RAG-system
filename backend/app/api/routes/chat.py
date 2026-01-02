"""Chat management endpoints."""

from fastapi import APIRouter, HTTPException
from typing import List
from backend.app.models.chat import Chat, ChatCreate, ChatList
from backend.app.services import chat_service

router = APIRouter()


@router.post("/new", response_model=Chat)
async def create_new_chat(chat_data: ChatCreate):
    """Create a new chat session."""
    try:
        chat = chat_service.create_chat(
            method=chat_data.method,
            pdf_name=chat_data.pdf_name,
            collection_name=chat_data.collection_name
        )
        return chat
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=ChatList)
async def list_chats():
    """List all chats."""
    try:
        chats = chat_service.list_chats()
        return ChatList(chats=chats, total=len(chats))
    except Exception as e:
        import traceback
        print(f"Error listing chats: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{chat_id}", response_model=Chat)
async def get_chat(chat_id: str):
    """Get a specific chat by ID."""
    try:
        chat = chat_service.get_chat(chat_id)
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")
        return chat
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error getting chat {chat_id}: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{chat_id}")
async def delete_chat(chat_id: str):
    """Delete a chat."""
    try:
        deleted = chat_service.delete_chat(chat_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Chat not found")
        return {"status": "success", "message": "Chat deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

