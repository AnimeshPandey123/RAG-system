# AI Researcher - React + FastAPI Implementation

This is a modern React + FastAPI implementation of the AI Researcher application, featuring a clean separation between frontend and backend.

## Architecture

- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS + shadcn/ui
- **Backend**: FastAPI + Python 3.10+ 
- **Database**: SQLite (chat history)
- **Vector Store**: ChromaDB (document embeddings)

## Quick Start with Docker

### Prerequisites

- Docker and Docker Compose installed
- `.env` file with your API keys (see `.env.example`)

### Starting the Application

1. **Build and start all services:**

```bash
docker-compose up --build
```

This will start:
- Backend API on `http://localhost:8000`
- Frontend on `http://localhost:3000`

2. **Access the application:**

Open your browser to `http://localhost:3000`

### Stopping the Application

```bash
docker-compose down
```

## Development Setup (Without Docker)

### Backend Setup

1. **Create a virtual environment:**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**

```bash
pip install -r backend/requirements.txt
```

3. **Set up environment variables:**

Create a `.env` file in the root directory with:
```
OPENAI_API_KEY=your_key_here
```

4. **Run the backend:**

```bash
cd /path/to/AI-Researcher
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at `http://localhost:8000`
- API documentation: `http://localhost:8000/docs`
- Alternative docs: `http://localhost:8000/redoc`

### Frontend Setup

1. **Install dependencies:**

```bash
cd frontend
npm install
```

2. **Create environment file:**

```bash
cp .env.example .env
```

3. **Run the development server:**

```bash
npm run dev
```

Frontend will be available at `http://localhost:3000`

## Features

### Phase 1 (MVP) - Implemented ✅

- ✅ Create new chat sessions
- ✅ Upload PDF documents
- ✅ Ask questions using Standard RAG (B0)
- ✅ View chat history
- ✅ Display answers with citations
- ✅ Delete chats
- ✅ Persistent storage (SQLite + ChromaDB)
- ✅ Modern, responsive UI
- ✅ Docker support

### Phase 2 (Complete)

- ✅ Advanced RAG methods (B1, B2, B2-NoState)
- ✅ Sub-question decomposition display
- Provider selection (OpenAI/Ollama) - planned
- Chat search and filtering - planned
- Export conversations - planned

### Phase 3 (Future)

- Real-time streaming responses
- Dark mode
- Markdown rendering improvements
- Code syntax highlighting
- Mobile optimization
- Multi-user support

## API Endpoints

### Health Check
- `GET /api/health` - Check API status

### Chat Management
- `POST /api/chat/new` - Create new chat
- `GET /api/chat/list` - List all chats
- `GET /api/chat/{chat_id}` - Get specific chat
- `DELETE /api/chat/{chat_id}` - Delete chat

### PDF & Questions
- `POST /api/pdf/upload` - Upload and process PDF
- `POST /api/pdf/{chat_id}/ask` - Ask question about PDF

## Project Structure

```
AI-Researcher/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── database.py          # SQLite operations
│   │   ├── api/routes/          # API endpoints
│   │   ├── models/              # Pydantic models
│   │   └── services/            # Business logic
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── contexts/            # Context providers
│   │   ├── hooks/               # Custom hooks
│   │   ├── services/            # API client
│   │   └── types/               # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── src/                         # Existing RAG modules
├── docker-compose.yml
└── config.yaml                  # LLM configuration
```

## Configuration

Edit `config.yaml` to configure:
- LLM models and providers
- Embedding models
- PDF extraction settings
- Chunking parameters
- Retrieval settings

## Troubleshooting

### Backend Issues

**Issue**: Module import errors
```bash
# Make sure you're in the project root
cd /path/to/AI-Researcher
# Run with module syntax
python -m uvicorn backend.app.main:app --reload
```

**Issue**: Database errors
```bash
# Remove existing database to start fresh
rm chat_history.db
# Restart the backend - it will recreate the database
```

### Frontend Issues

**Issue**: API connection errors
- Check that backend is running on port 8000
- Verify `VITE_API_URL` in `.env`
- Check browser console for CORS errors

**Issue**: Build errors
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Docker Issues

**Issue**: Port already in use
```bash
# Find and kill process using the port
lsof -ti:8000 | xargs kill -9  # Backend
lsof -ti:3000 | xargs kill -9  # Frontend
```

**Issue**: Volume permission errors
```bash
# Reset volumes
docker-compose down -v
docker-compose up --build
```

## Comparison with Streamlit Version

| Feature | Streamlit (demo.py) | React + FastAPI |
|---------|-------------------|-----------------|
| UI Framework | Streamlit | React + Tailwind |
| Backend | Integrated | Separate FastAPI |
| State Management | Session state | React Context |
| Deployment | Single container | Multi-container |
| API | None | RESTful API |
| Customization | Limited | Full control |
| Mobile Support | Basic | Better |
| Real-time Updates | Auto-refresh | Optimistic updates |

## Contributing

1. Create a feature branch
2. Make your changes
3. Test both frontend and backend
4. Submit a pull request

## License

Same as the main project.

