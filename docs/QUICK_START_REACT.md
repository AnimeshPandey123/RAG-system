# Quick Start Guide - React + FastAPI Version

## Getting Started in 3 Steps

### 1. Prerequisites

Make sure you have installed:
- Docker and Docker Compose
- Your OpenAI API key (or Ollama installed locally)

### 2. Configuration

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-actual-key-here
```

### 3. Start the Application

Run the startup script:

```bash
./start-dev.sh
```

Or manually with docker-compose:

```bash
docker-compose up --build
```

**That's it!** The application will start:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## First-Time Usage

1. **Open your browser** to http://localhost:3000
2. **Click "New Chat"** in the sidebar
3. **Select a RAG method** (start with "B0 - Standard RAG")
4. **Upload a PDF** - drag and drop or click to browse
5. **Wait for processing** - this takes 30-60 seconds
6. **Ask your first question** - try "What are the main contributions?"
7. **View the answer** with citations

## Stopping the Application

Press `Ctrl+C` in the terminal, or run:

```bash
docker-compose down
```

## Troubleshooting

### "Port already in use"

```bash
# Kill processes on ports 3000 and 8000
lsof -ti:3000 | xargs kill -9
lsof -ti:8000 | xargs kill -9
```

### "Cannot connect to backend"

1. Check backend is running: http://localhost:8000/api/health
2. Check Docker logs: `docker-compose logs backend`
3. Verify `.env` file has correct API key

### "PDF upload fails"

1. Ensure PDF is a valid academic paper
2. Check file size (< 50MB recommended)
3. Check Docker logs: `docker-compose logs backend`
4. Verify OpenAI API key is valid and has credits

### "Frontend won't load"

1. Check Docker logs: `docker-compose logs frontend`
2. Try rebuilding: `docker-compose up --build`
3. Clear browser cache

## Development Mode (Without Docker)

### Backend

```bash
# Install dependencies
pip install -r backend/requirements.txt

# Run backend
cd /path/to/AI-Researcher
python -m uvicorn backend.app.main:app --reload --port 8000
```

### Frontend

```bash
# Install dependencies
cd frontend
npm install

# Run frontend
npm run dev
```

## Next Steps

- Try different RAG methods (B0, B1, B2, B2-NoState all available)
- Upload different PDFs
- Compare results across methods
- Export conversations (Phase 3)

## Support

For issues, check:
- README_REACT.md - Full documentation
- API Docs: http://localhost:8000/docs
- Docker logs: `docker-compose logs`

