"""PDF processing endpoints."""

import os
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from backend.app.services import rag_service, chat_service
from backend.app.models.request import QuestionRequest, QuestionResponse
from backend.app.models.chat import Message

router = APIRouter()


@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    chat_id: str = Form(...),
    method: str = Form("B0 - Standard RAG")
):
    """Upload and process a PDF file."""
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        # Process PDF
        vector_store, paper_id, collection_name = rag_service.process_pdf(tmp_path, chat_id)
        
        # Clean up temp file
        os.unlink(tmp_path)
        
        # Update chat with collection info
        chat_service.update_chat_collection(chat_id, collection_name, file.filename)
        
        return {
            "status": "success",
            "message": "PDF processed successfully",
            "collection_name": collection_name,
            "paper_id": paper_id,
            "filename": file.filename
        }
    
    except Exception as e:
        # Clean up temp file on error
        if 'tmp_path' in locals():
            try:
                os.unlink(tmp_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{chat_id}/ask", response_model=QuestionResponse)
async def ask_question(chat_id: str, request: QuestionRequest):
    """Ask a question about the PDF."""
    try:
        # Get chat to verify it exists and has a collection
        chat = chat_service.get_chat(chat_id)
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")
        
        print(f"Chat retrieved - ID: {chat.id}, collection_name: '{chat.collection_name}'")
        
        if not chat.collection_name or not chat.collection_name.startswith('chat_'):
            raise HTTPException(
                status_code=400, 
                detail="No PDF uploaded for this chat. Please upload a PDF first or create a new chat."
            )
        
        # Use chat's method if not specified in request
        method = request.method or chat.method
        
        # Generate answer
        print(f"Generating answer for chat {chat_id}, question: {request.question[:50]}...")
        result = rag_service.generate_answer(
            question=request.question,
            collection_name=chat.collection_name,
            method=method,
            provider="openai"  # Can be made configurable later
        )
        print(f"Answer generated successfully")
        
        # Create message object
        # Convert citations to Citation objects if they're dicts
        citations = result.get('citations')
        if citations:
            from backend.app.models.chat import Citation
            citations = [Citation(**c) if isinstance(c, dict) else c for c in citations]
        
        sub_question_details = result.get('sub_question_details')
        print(f"DEBUG: sub_question_details in result: {sub_question_details is not None}, length: {len(sub_question_details) if sub_question_details else 0}")
        if sub_question_details:
            print(f"DEBUG: First sub_question_detail: {sub_question_details[0] if sub_question_details else 'None'}")
        
        message = Message(
            question=request.question,
            answer=result['answer'],
            timestamp=result['timestamp'],
            method=method,
            citations=citations,
            sub_questions=result.get('sub_questions'),
            sub_question_details=sub_question_details,
            execution_trace=result.get('execution_trace')
        )
        
        print(f"DEBUG: Message created with sub_question_details: {message.sub_question_details is not None}")
        
        # Save message to chat
        chat_service.add_message(chat_id, message)
        print(f"Message saved to chat")
        
        return QuestionResponse(**result)
    
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"Error asking question for chat {chat_id}: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

