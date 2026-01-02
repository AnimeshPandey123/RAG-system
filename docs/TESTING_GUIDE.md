# Testing Guide - React + FastAPI Implementation

## Pre-Testing Checklist

Before running tests, ensure:

- [ ] Docker and Docker Compose are installed
- [ ] `.env` file exists with valid `OPENAI_API_KEY`
- [ ] Ports 3000 and 8000 are available
- [ ] Have a test PDF file ready (academic paper)

## Manual Testing Guide

### Test 1: Backend Health Check

```bash
# Start services
docker-compose up --build

# In another terminal, test health endpoint
curl http://localhost:8000/api/health
```

**Expected**: JSON response with status "healthy"

### Test 2: Frontend Loads

1. Open browser to http://localhost:3000
2. Should see "AI Researcher" title
3. Should see "New Chat" button
4. Sidebar should show "No chats yet"

**Expected**: Clean UI loads without errors

### Test 3: Create New Chat

1. Click "New Chat" button
2. Dialog should appear with method selection
3. Select "B0 - Standard RAG"
4. Click "Continue to Upload"

**Expected**: Dialog transitions to upload screen

### Test 4: Upload PDF

1. In upload dialog, drag and drop a PDF or click to browse
2. Select an academic paper PDF
3. File should appear in the preview
4. Click "Upload and Process"
5. Wait for processing (30-60 seconds)

**Expected**: 
- Progress indicator shows
- Success message appears
- Dialog closes
- Chat appears in sidebar
- PDF name shows in chat info

### Test 5: Ask First Question

1. In the question textarea, type: "What are the main contributions of this paper?"
2. Press Enter or click Send button
3. Wait for response (10-30 seconds)

**Expected**:
- Question appears as user message
- Loading indicator shows
- Answer appears with proper formatting
- Timestamp is displayed
- Citations section is expandable (if citations exist)

### Test 6: Ask Follow-up Question

1. Type another question: "What methodology was used?"
2. Send the question
3. Wait for response

**Expected**:
- New Q&A pair appears
- Chat history maintains both conversations
- Messages are scrollable

### Test 7: Check Persistence

1. Refresh the browser (F5)
2. Chat should still be in sidebar
3. Click on the chat
4. All previous messages should load

**Expected**:
- Chat history persists across refreshes
- Messages are retrieved from database

### Test 8: Create Multiple Chats

1. Click "New Chat"
2. Select different method (try B1)
3. Upload same or different PDF
4. Ask a question

**Expected**:
- Multiple chats appear in sidebar
- Each chat maintains its own context
- Can switch between chats

### Test 9: Delete Chat

1. Click the trash icon on a chat in sidebar
2. Confirm deletion
3. Chat should be removed

**Expected**:
- Chat removed from sidebar
- If current chat, view resets to welcome screen
- Database updated (check with refresh)

### Test 10: API Documentation

1. Navigate to http://localhost:8000/docs
2. Should see FastAPI Swagger UI
3. Try the health check endpoint

**Expected**:
- Interactive API documentation
- Can test endpoints directly

## Integration Test Scenarios

### Scenario 1: End-to-End Happy Path

```
1. Start fresh (no existing chats)
2. Create new chat with B0 method
3. Upload test PDF (e.g., lewis2020.pdf)
4. Ask 3-5 questions about the paper
5. Check citations are returned
6. Verify chat history saves
7. Refresh browser
8. Verify persistence works
9. Delete the chat
10. Verify chat is gone
```

**Success Criteria**: All steps complete without errors

### Scenario 2: Multiple PDFs, Multiple Chats

```
1. Create Chat A with PDF 1
2. Create Chat B with PDF 2  
3. Ask question in Chat A
4. Switch to Chat B
5. Ask question in Chat B
6. Switch back to Chat A
7. Verify correct context maintained
```

**Success Criteria**: No context bleeding between chats

### Scenario 3: Error Handling

```
1. Try to upload non-PDF file
   Expected: Error message
2. Try to ask question without uploading PDF
   Expected: Appropriate message
3. Try with invalid API key
   Expected: Clear error message
```

## Automated Testing (Future)

### Backend Tests

```bash
cd backend
pytest tests/
```

### Frontend Tests

```bash
cd frontend
npm run test
```

## Performance Testing

### Load Time Metrics

- Frontend initial load: < 2 seconds
- PDF processing: 30-60 seconds (depends on PDF size)
- Question answering: 10-30 seconds (depends on question complexity)
- Chat switching: < 1 second

### PDF Size Limits

Test with various PDF sizes:
- Small (1-5 pages): Should work smoothly
- Medium (10-20 pages): Expected processing time
- Large (50+ pages): May take longer, watch for timeouts

## Common Issues and Solutions

### Backend Not Starting

```bash
# Check logs
docker-compose logs backend

# Common fixes:
# 1. Check .env file has OPENAI_API_KEY
# 2. Verify port 8000 is free
# 3. Check Python dependencies installed
```

### Frontend Not Loading

```bash
# Check logs
docker-compose logs frontend

# Common fixes:
# 1. Clear browser cache
# 2. Check port 3000 is free
# 3. Verify node_modules installed
# 4. Check VITE_API_URL in frontend/.env
```

### PDF Upload Fails

```bash
# Check backend logs
docker-compose logs backend | grep ERROR

# Common causes:
# 1. Invalid or corrupted PDF
# 2. PDF too large
# 3. OpenAI API issues
# 4. ChromaDB errors
```

### Citations Not Showing

```
# Verify in backend response:
# 1. Check if citations are in the response
# 2. Check frontend console for errors
# 3. Verify MessageBubble component renders citations
```

## Test Data

Use these test PDFs from the repo:
- `data/papers/lewis2020.pdf` - RAG paper
- `data/papers/tan2023.pdf` - Another academic paper

## Test Questions

Good test questions for academic papers:
1. "What are the main contributions of this paper?"
2. "What methodology was used in this research?"
3. "What were the key results and findings?"
4. "What are the limitations mentioned?"
5. "What future work is suggested?"

## Success Metrics

All tests pass if:
- ✅ Backend health check responds
- ✅ Frontend loads and displays correctly
- ✅ Can create new chats
- ✅ Can upload and process PDFs
- ✅ Can ask questions and get answers
- ✅ Citations are displayed when available
- ✅ Chat history persists across refreshes
- ✅ Can switch between multiple chats
- ✅ Can delete chats
- ✅ No console errors in browser
- ✅ No critical errors in backend logs

## Reporting Issues

When reporting issues, include:
1. Steps to reproduce
2. Expected vs actual behavior
3. Backend logs: `docker-compose logs backend > backend.log`
4. Frontend logs: Browser console screenshot
5. Environment: OS, Docker version, Browser
6. Screenshots or videos if applicable

