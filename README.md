# RAG + Query Decomposition for Academic Paper QA

A complete RAG system with query decomposition for answering questions about academic papers, grounded in established research (Lewis et al. RAG, Tan et al. POSTTEXT, Zhou et al. Least-to-Most, Press et al. Self-Ask).

**📖 For detailed explanation of how the system works and model selection, see [HOW_IT_WORKS.md](HOW_IT_WORKS.md)**

**🔄 Need to switch between OpenAI and Ollama? See [PROVIDER_GUIDE.md](PROVIDER_GUIDE.md)**

**🦙 Want to run completely offline with Ollama only? See [OLLAMA_ONLY_SETUP.md](OLLAMA_ONLY_SETUP.md)**

## Architecture

### System Overview

```mermaid
flowchart TD
    PDF[PDF Papers] --> Extract[PDF Extraction<br/>PyMuPDF]
    Extract --> Chunk[Chunking<br/>Tokenizer-backed]
    Chunk --> Embed[Embeddings<br/>OpenAI/Ollama/HuggingFace]
    Embed --> VectorStore[Vector Store<br/>ChromaDB]
    
    Query[User Query] --> Method{Select Method}
    Method -->|B0| B0Retrieve[Retrieve Top-K<br/>Dense Search]
    Method -->|B1/B2| Decompose[Query Decomposition<br/>LLM-based]
    
    Decompose --> SubQ1[Sub-Question 1]
    Decompose --> SubQ2[Sub-Question 2]
    Decompose --> SubQ3[Sub-Question N]
    
    SubQ1 --> Retrieve1[Per-SubQ Retrieval<br/>Section-aware]
    SubQ2 --> Retrieve2[Per-SubQ Retrieval<br/>Section-aware]
    SubQ3 --> RetrieveN[Per-SubQ Retrieval<br/>Section-aware]
    
    B0Retrieve --> Rerank{Reranking?}
    Retrieve1 --> Rerank
    Retrieve2 --> Rerank
    RetrieveN --> Rerank
    
    Rerank -->|Yes| CrossEncoder[Cross-Encoder<br/>Reranking]
    Rerank -->|No| Generate
    CrossEncoder --> Generate
    
    Generate -->|B0| BaselineGen[Baseline Generator<br/>Citation-aware]
    Generate -->|B1| ProvenanceGen[Provenance Generator<br/>Parallel Synthesis]
    Generate -->|B2| ExecutableGen[Executable Generator<br/>Sequential with State]
    
    BaselineGen --> Conflict{Conflict<br/>Resolution?}
    ProvenanceGen --> Conflict
    ExecutableGen --> Conflict
    
    Conflict -->|Yes| Resolve[Conflict Resolver<br/>Section Precedence]
    Conflict -->|No| Answer
    Resolve --> Answer[Structured Answer<br/>with Citations]
    
    VectorStore --> B0Retrieve
    VectorStore --> Retrieve1
    VectorStore --> Retrieve2
    VectorStore --> RetrieveN
```

### Backend-Frontend Architecture

```mermaid
flowchart LR
    Frontend[React Frontend<br/>TypeScript + Tailwind] --> API[FastAPI Backend<br/>REST API]
    API --> RAGService[RAG Service<br/>Method Routing]
    API --> ChatService[Chat Service<br/>SQLite]
    
    RAGService --> VectorStore[Vector Store<br/>ChromaDB]
    RAGService --> Decompose[Decomposition<br/>Planner]
    RAGService --> Generator[Answer Generator<br/>B0/B1/B2]
    
    ChatService --> SQLite[(SQLite Database<br/>chat_history.db)]
    
    Generator --> LLM[LLM Provider<br/>OpenAI/Ollama]
    Decompose --> LLM
```

## RAG Methods: Detailed Algorithm Descriptions

The system implements four RAG methods, each with distinct algorithms for handling complex questions.

### B0 - Standard RAG (Baseline)

**Algorithm Steps:**
1. **Query Input**: Receive user question
2. **Retrieval**: Perform dense similarity search (MIPS) via ChromaDB
   - Retrieve top-k documents (default k=5)
   - No decomposition, single retrieval pass
3. **Generation**: Generate answer using retrieved context
   - Prompt: [`CITATION_PROMPT`](src/generation/prompts.py) or `BASELINE_RAG_PROMPT`
   - Citation extraction from answer text
4. **Output**: Answer with citations `[Page X, Section Y]`

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator`

**When to Use**: Simple, single-part questions that don't require decomposition.

### B1 - Parallel Decomposition

**Algorithm Steps:**
1. **Query Decomposition**: Decompose question into sub-questions with dimensions
   - LLM-based decomposition using Self-Ask/Least-to-Most format
   - Each sub-question tagged with academic dimension (Contributions, Methodology, etc.)
   - Expected evidence types and stop conditions assigned
2. **Parallel Retrieval**: Retrieve documents for each sub-question independently
   - Per-sub-question retriever with section boosting
   - Section filtering based on dimension → section mapping
3. **Parallel Answer Generation**: Answer each sub-question independently
   - Dimension-specific prompts
   - Structured format: Claim → Evidence → Citation
4. **Synthesis**: Combine dimension answers into final answer
   - Remove redundancy
   - Prioritize: Contributions > Methodology > Results > Others
   - Maximum 250 words, 5-7 key claims

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ProvenanceAwareGenerator.generate_structured()`

**When to Use**: Multi-part questions requiring answers across different paper sections.

### B2 - Executable Decomposition (Sequential with State)

**Algorithm Steps:**
1. **Query Decomposition**: Same as B1
2. **Sequential Execution** (with state passing):
   - For each sub-question in order:
     a. Retrieve documents for current sub-question
     b. Build context from:
        - Previous sub-question answers (state)
        - Current retrieved documents
     c. Generate answer using both previous state and current context
     d. Update execution state with current answer
3. **Execution Trace**: Track all sub-question answers with metadata
4. **Final Synthesis**: Synthesize from execution trace
   - Construct coherent narrative following reasoning chain
   - Preserve logical flow from sequential execution
   - Maximum 250 words

**Key Innovation**: Later sub-questions can reference and build upon earlier answers, enabling compositional reasoning.

**Implementation**: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator` with `use_state_passing=True`

**Prompt Template**: [`EXECUTABLE_STEP_PROMPT`](src/generation/prompts.py) (includes previous context)

**When to Use**: Complex questions where later parts depend on earlier reasoning.

### B2-NoState - Sequential Without State (Ablation)

**Algorithm Steps:**
1. **Query Decomposition**: Same as B1 and B2
2. **Sequential Execution** (without state):
   - For each sub-question in order:
     a. Retrieve documents for current sub-question
     b. Generate answer using ONLY current context (no previous answers)
     c. Track answer in execution trace
3. **Final Synthesis**: Same as B2

**Key Difference**: No access to previous answers during generation.

**Implementation**: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator` with `use_state_passing=False`

**Prompt Template**: [`SEQUENTIAL_NO_STATE_PROMPT`](src/generation/prompts.py) (no previous context)

**When to Use**: Ablation study to test importance of state passing.

## Features

### Core RAG Methods

The system implements four distinct RAG methods for answering questions about academic papers:

1. **B0 - Standard RAG**: Baseline retrieval-augmented generation with citations
   - Single-pass retrieval and generation
   - Citation-aware prompts for attribution
   - Implementation: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator`

2. **B1 - Parallel Decomposition**: Query decomposed into sub-questions, answered in parallel, then synthesized
   - Multi-dimensional question handling
   - Dimension-based retrieval and answer generation
   - Final synthesis from dimension answers
   - Implementation: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ProvenanceAwareGenerator`

3. **B2 - Executable Decomposition**: Sequential execution with state passing (Least-to-Most style)
   - Sub-questions executed in order with access to previous answers
   - State passing enables compositional reasoning
   - Execution trace tracking
   - Implementation: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator`

4. **B2-NoState**: Sequential execution without state (ablation study)
   - Same as B2 but without state passing
   - Tests importance of compositional reasoning
   - Implementation: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator` with `use_state_passing=False`

### Advanced Features

- **Query Decomposition**: LLM-based decomposition into dimension-tagged sub-questions (Self-Ask/Least-to-Most format)
  - Implementation: [`src/decomposition/planner.py`](src/decomposition/planner.py)
  - 9 academic dimensions (Contributions, Methodology, Results, etc.)
  - Rule-based fallback for reliability

- **Hybrid Retrieval**: Dense + BM25 ensemble retrieval
  - Implementation: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `HybridRetriever`
  - Weighted combination (default 0.5/0.5)
  - Per-sub-question retrieval with section boosting

- **Reranking**: Cross-encoder reranking (sentence-transformers)
  - Implementation: [`src/retrieval/reranker.py`](src/retrieval/reranker.py)
  - Model: `cross-encoder/ms-marco-MiniLM-L-6-v2`
  - Optional Cohere API reranking

- **Provenance-aware Generation**: POSTTEXT PAG structure with claim → evidence → citation mapping
  - Structured answer format
  - Multi-part question handling
  - Dimension-based synthesis

- **Conflict Resolution**: Deterministic merge policy for contradictory evidence
  - Section precedence hierarchy
  - Implementation: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ConflictResolver`

- **Accurate Evaluation**: Attribution precision, completeness, hallucination breakdown
  - Implementation: [`src/evaluation/`](src/evaluation/)
  - LLM-based attribution checking

## Query Decomposition Algorithm

The query decomposition system breaks complex questions into structured sub-questions with academic dimension tags.

### LLM-Based Decomposition

**Implementation**: [`src/decomposition/planner.py`](src/decomposition/planner.py) - `QueryPlanner`

**Algorithm Steps:**
1. **Prompt Construction**: Build prompt with:
   - Available academic dimensions and descriptions
   - Format instructions (Pydantic schema)
   - User query
2. **LLM Invocation**: Call LLM with decomposition prompt
   - Model: Configurable (default: `gpt-4` or decomposition model from config)
   - Temperature: 0.0 (deterministic)
3. **Structured Parsing**: Parse LLM response using Pydantic
   - Schema: `QueryDecomposition` with `List[SubQuestion]`
   - Each `SubQuestion` contains:
     - `dimension`: Academic dimension label
     - `sub_question`: Decomposed question text
     - `expected_evidence_type`: Where to look (e.g., "limitations section")
     - `stop_condition`: What to return if not found
     - `order`: Sequential order (1, 2, 3...)
     - `preferred_sections`: Sections to prioritize
     - `exclude_sections`: Sections to avoid
4. **Section Mapping**: Add section hints based on dimension
   - Dimension → Section mapping (e.g., Methodology → ["Method", "Methods", "Methodology"])
   - Exclude: References, Appendix, Acknowledgments

**Format**: Self-Ask/Least-to-Most format with structured output.

### Rule-Based Fallback

**Implementation**: [`src/decomposition/planner.py`](src/decomposition/planner.py) - `_rule_based_decompose()`

**Algorithm Steps:**
1. **Keyword Detection**: Check for split keywords ("and", "plus", "also", "compare", "both")
2. **Single Question**: If no split keywords:
   - Determine dimension using keyword matching
   - Return single sub-question
3. **Multi-Part Splitting**: If split keywords found:
   - Split by "and" or "compare"/"vs"
   - For each part:
     - Determine dimension via keyword matching
     - Create sub-question with dimension tag
     - Assign order sequentially

**Keyword-to-Dimension Mapping**: [`src/decomposition/dimensions.py`](src/decomposition/dimensions.py) - `get_dimension_for_keyword()`

### Academic Dimensions

**Implementation**: [`src/decomposition/dimensions.py`](src/decomposition/dimensions.py)

**Defined Dimensions:**
1. **Contributions**: Main contributions and novel aspects
2. **Problem and Motivation**: Problem statement, motivation, research questions
3. **Methodology**: Methods, algorithms, and approaches
4. **Experimental Setup**: Datasets, metrics, baselines, experimental design
5. **Results**: Experimental results, performance metrics, findings
6. **Limitations**: Limitations, weaknesses, and constraints
7. **Future Work**: Future directions and open questions
8. **Related Work**: Related research and comparisons
9. **Abstract**: Summary and overview
10. **General**: General information not fitting other categories

**Dimension Descriptions**: Used in LLM prompts to guide decomposition.

**Expected Evidence Types**: Each dimension has associated evidence location hints (e.g., "limitations section", "abstract intro", "experiment table").

## Installation

### Prerequisites

- Python 3.8 or higher
- Node.js 16+ and npm (for frontend)
- OpenAI API key (or Ollama for local LLMs)

### Backend Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd AI-Researcher
```

2. **Install Python dependencies:**
```bash
# Option 1: Install from requirements.txt (recommended)
pip install --upgrade -r requirements.txt

# Option 2: Use installation script
chmod +x install.sh
./install.sh

# Option 3: Manual install core dependencies
pip install --upgrade \
  langchain langchain-core langchain-community \
  langchain-openai langchain-chroma \
  fastapi uvicorn sqlite3 \
  pymupdf tiktoken chromadb \
  sentence-transformers pydantic pyyaml
```

3. **Set up environment variables:**
```bash
# For OpenAI (recommended for best results)
export OPENAI_API_KEY="your-openai-api-key-here"

# Or create .env file:
echo "OPENAI_API_KEY=your-openai-api-key-here" > .env
```

4. **Optional: Install Ollama for local LLMs:**
```bash
# Install Ollama from https://ollama.ai
# Then pull models:
ollama pull llama2
ollama pull mistral
# For embeddings:
ollama pull nomic-embed-text
```

### Frontend Installation

1. **Navigate to frontend directory:**
```bash
cd frontend
```

2. **Install dependencies:**
```bash
npm install
```

3. **Build for production (optional):**
```bash
npm run build
```

### Quick Start (Development)

1. **Start backend:**
```bash
# From project root
uvicorn backend.app.main:app --reload --port 8000
```

2. **Start frontend:**
```bash
# From frontend directory
npm run dev
```

3. **Or use the development script:**
```bash
# From project root
chmod +x start-dev.sh
./start-dev.sh
```

### Docker Installation (Optional)

1. **Build and run with Docker Compose:**
```bash
docker-compose up --build
```

This starts both backend and frontend services.

### Verify Installation

1. **Check backend:**
```bash
curl http://localhost:8000/api/health
```

2. **Check frontend:**
Open http://localhost:5173 (or port shown in npm output)

3. **Test PDF upload:**
- Open frontend in browser
- Create new chat
- Upload a PDF
- Ask a question

## Configuration

The system is configured via `config.yaml`. All settings are documented below.

### LLM Configuration

```yaml
llm:
  provider: "openai"  # or "ollama"
  api_key: null  # Set via OPENAI_API_KEY env var
  generation_model: "gpt-4"  # Model for answer generation
  decomposition_model: "gpt-4"  # Model for query decomposition
  attribution_model: "gpt-4"  # Model for attribution checking
  fallback_model: "gpt-3.5-turbo"  # Fallback if primary fails
  temperature: 0.0  # Generation temperature (0.0 = deterministic)
```

**Provider Options:**
- `openai`: Use OpenAI API (requires API key)
- `ollama`: Use local Ollama instance

### Ollama Configuration

```yaml
ollama:
  base_url: "http://localhost:11434"  # Ollama server URL
```

**Setup Steps:**
1. Install Ollama from https://ollama.ai
2. Pull a model: `ollama pull llama2` (or `mistral`, `llama3`, etc.)
3. Start Ollama: `ollama serve`
4. Update `config.yaml` with `provider: "ollama"` and model names

### Embeddings Configuration

```yaml
embeddings:
  provider: "openai"  # "openai", "ollama", or "sentence-transformers"
  model: "text-embedding-3-small"  # Embedding model name
```

**Provider-Specific Models:**
- **OpenAI**: `text-embedding-3-small`, `text-embedding-3-large`, `text-embedding-ada-002`
- **Ollama**: `nomic-embed-text`, `all-minilm`
- **Sentence-Transformers**: `all-MiniLM-L6-v2`, `all-mpnet-base-v2`

### PDF Extraction Configuration

```yaml
pdf_extraction:
  min_text_length: 100  # Minimum characters per page to consider valid
  min_text_density: 0.5  # Minimum text density (chars/area) threshold
  extract_sections: true  # Whether to extract section headings
```

**Quality Gates**: Pages failing these checks are marked as invalid but still processed.

### Chunking Configuration

```yaml
chunking:
  method: "tokenizer-backed"  # "tokenizer-backed" or "section-based"
  chunk_size: 512  # Target chunk size in tokens
  chunk_overlap: 100  # Overlap between chunks in tokens
  encoding_name: "cl100k_base"  # Tokenizer encoding (for OpenAI)
  max_characters: 2000  # Fallback: max chars per chunk
  char_overlap: 200  # Fallback: char overlap
```

**Tokenizer-Backed**: Uses `tiktoken` for accurate token counting (recommended).

**Section-Based**: Fallback using character limits (less accurate).

### Vector Store Configuration

```yaml
vector_store:
  persist_directory: "./chroma_db"  # ChromaDB storage directory
  collection_name: "academic_papers"  # Default collection name (overridden per chat)
  embedding_model: "text-embedding-3-small"  # Embedding model
  auto_clear: true  # Clear collection before adding new paper (single-paper mode)
```

**Collection-per-Chat**: Each chat gets its own collection (`chat_{chat_id}`).

### Retrieval Configuration

```yaml
retrieval:
  top_k: 5  # Number of documents to retrieve
  search_type: "similarity"  # "similarity" or "mmr"
  use_hybrid: false  # Enable hybrid (BM25 + Dense) retrieval
  dense_weight: 0.5  # Weight for dense retrieval (BM25 gets 1 - dense_weight)
  section_boosting: true  # Enable section-aware retrieval
```

**Hybrid Retrieval**: Combines semantic (dense) and keyword (BM25) matching.

### Reranking Configuration

```yaml
reranking:
  enabled: false  # Enable reranking
  method: "cross-encoder"  # "cross-encoder" or "cohere"
  model_name: "cross-encoder/ms-marco-MiniLM-L-6-v2"  # Cross-encoder model
  use_cohere: false  # Use Cohere API (requires COHERE_API_KEY)
  cohere_api_key: null  # Set via COHERE_API_KEY env var
  rerank_top_n: 20  # Number of documents to rerank
  return_top_k: 5  # Number of top documents to return after reranking
```

**Cross-Encoder**: Local model, no API key required.

**Cohere**: Requires API key, more accurate but adds external dependency.

### Decomposition Configuration

```yaml
decomposition:
  use_llm: true  # Use LLM for decomposition (vs rule-based)
  use_fallback: true  # Fall back to rule-based if LLM fails
  dimensions:  # Available academic dimensions
    - Contributions
    - Problem and Motivation
    - Methodology
    - Experimental Setup
    - Results
    - Limitations
    - Future Work
    - Related Work
    - Abstract
    - General
```

**LLM Decomposition**: More accurate but requires LLM API call.

**Rule-Based Fallback**: Keyword-based, works offline.

### Generation Configuration

```yaml
generation:
  use_conflict_resolution: true  # Enable conflict resolution
  conflict_precedence:  # Section precedence (higher = more important)
    - Results
    - Experimental Results
    - Methodology
    - Methods
    - Discussion
    - Body
    - Abstract
    - Introduction
    - Related Work
  citation_format: '[Page X, Section Y]'  # Citation format string
```

### Conflict Resolution Configuration

```yaml
conflict_resolution:
  enabled: true  # Enable conflict detection and resolution
  precedence_hierarchy:  # Section precedence scores
    Results: 4
    Experimental Results: 4
    Methodology: 3
    Methods: 3
    Discussion: 3
    Body: 2
    Abstract: 1
    Introduction: 1
    Related Work: 0
  conflict_detection_threshold: 0.5  # Threshold for conflict detection
```

### Evaluation Configuration

```yaml
evaluation:
  dataset_path: "./data/evaluation"  # Path to evaluation dataset
  metrics:
    - attribution_precision
    - attribution_recall
    - completeness
    - hallucination_breakdown
    - retrieval_quality
  attribution_checker:
    method: "llm-based"  # "llm-based" or "similarity"
    llm_model: "gpt-4"  # Model for attribution checking
    similarity_threshold: 0.7  # Similarity threshold (if using similarity method)
```

## Usage

### Web Interface (Recommended)

1. **Start the backend:**
```bash
uvicorn backend.app.main:app --reload --port 8000
```

2. **Start the frontend:**
```bash
cd frontend
npm run dev
```

3. **Open in browser:**
- Navigate to http://localhost:5173 (or port shown in terminal)
- Create a new chat
- Select RAG method (B0, B1, B2, or B2-NoState)
- Upload a PDF
- Ask questions about the paper

**Features:**
- Multiple chat sessions
- Method selection per chat
- Citation display
- Execution trace visualization (B2)
- Sub-question details (B1)
- Chat history persistence

### CLI Demo

```bash
python index.py <pdf_path> "<question>" [--mode baseline|decomposed|both]
```

**Examples:**
```bash
# Baseline RAG
python index.py data/papers/paper.pdf "What is the main contribution?" --mode baseline

# Decomposed RAG
python index.py data/papers/paper.pdf "What are the main contributions and limitations?" --mode decomposed

# Both methods (comparison)
python index.py data/papers/paper.pdf "What are the main contributions and limitations?" --mode both
```

**Modes:**
- `baseline`: Standard RAG (B0)
- `decomposed`: Query decomposition (B1)
- `both`: Run both and compare results

### Streamlit Demo

```bash
streamlit run demo.py
```

Upload a PDF and ask questions interactively. Good for quick testing.

### API Usage

**Create Chat:**
```bash
curl -X POST http://localhost:8000/api/chat/new \
  -H "Content-Type: application/json" \
  -d '{"method": "B0 - Standard RAG"}'
```

**Upload PDF:**
```bash
curl -X POST http://localhost:8000/api/pdf/upload \
  -F "file=@paper.pdf" \
  -F "chat_id=<chat_id>" \
  -F "method=B0 - Standard RAG"
```

**Ask Question:**
```bash
curl -X POST http://localhost:8000/api/chat/<chat_id>/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the main contributions?", "method": "B0 - Standard RAG"}'
```

## Project Structure

```
AI-Researcher/
├── src/
│   ├── ingestion/          # PDF extraction and chunking
│   ├── retrieval/          # Vector store, retriever, reranker
│   ├── decomposition/       # Query decomposition planner
│   ├── generation/          # Answer generation and synthesis
│   ├── evaluation/         # Metrics and evaluation
│   └── utils/              # Citation utilities
├── data/
│   ├── papers/             # PDF papers directory
│   └── evaluation/         # Evaluation dataset
├── backend/                # FastAPI backend
│   ├── app/
│   │   ├── api/routes/     # API endpoints
│   │   ├── services/       # Business logic
│   │   ├── models/         # Pydantic models
│   │   └── database.py     # SQLite database
│   └── requirements.txt    # Backend dependencies
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── contexts/       # React contexts
│   │   ├── hooks/          # Custom hooks
│   │   └── services/      # API client
│   └── package.json        # Frontend dependencies
├── notebooks/              # Error analysis notebook
├── config.yaml             # Configuration file
└── requirements.txt        # Dependencies
```

## Backend Architecture

The backend is built with FastAPI and provides REST API endpoints for chat management, PDF processing, and question answering.

### API Endpoints

**Implementation**: [`backend/app/api/routes/`](backend/app/api/routes/)

#### Chat Management (`/api/chat/`)
- **POST `/api/chat/new`**: Create new chat session
  - Request: `ChatCreate` (method, pdf_name, collection_name)
  - Response: `Chat` object with ID and metadata
- **GET `/api/chat/list`**: List all chats
  - Response: `ChatList` with array of chats
- **GET `/api/chat/{chat_id}`**: Get specific chat
  - Response: `Chat` with messages
- **DELETE `/api/chat/{chat_id}`**: Delete chat

#### PDF Upload (`/api/pdf/`)
- **POST `/api/pdf/upload`**: Upload and process PDF
  - Request: Multipart form with file, chat_id, method
  - Process: Extract PDF → Chunk → Create vector store
  - Response: Success status with collection_name

#### Question Answering (`/api/chat/{chat_id}/ask`)
- **POST `/api/chat/{chat_id}/ask`**: Ask question
  - Request: `QuestionRequest` (question, method)
  - Process: Generate answer using selected RAG method
  - Response: `Message` with answer, citations, sub_questions, execution_trace

### Services

**RAG Service** ([`backend/app/services/rag_service.py`](backend/app/services/rag_service.py)):
- `process_pdf()`: PDF extraction, chunking, vector store creation
- `generate_answer()`: Route to appropriate RAG method (B0, B1, B2, B2-NoState)
- `load_vector_store()`: Load existing vector store from collection name

**Chat Service** ([`backend/app/services/chat_service.py`](backend/app/services/chat_service.py)):
- `create_chat()`: Create new chat in database
- `get_chat()`: Retrieve chat with messages
- `list_chats()`: Get all chats ordered by last_updated
- `add_message()`: Save message to database
- `delete_chat()`: Remove chat and messages
- `update_chat_collection()`: Link chat to vector store collection

### Database

**Implementation**: [`backend/app/database.py`](backend/app/database.py)

**Schema**:
- **chats table**:
  - `id` (TEXT PRIMARY KEY): UUID
  - `title` (TEXT): Chat title
  - `method` (TEXT): RAG method (B0, B1, B2, B2-NoState)
  - `pdf_name` (TEXT): Uploaded PDF filename
  - `collection_name` (TEXT): ChromaDB collection name
  - `created_at` (TEXT): Timestamp
  - `last_updated` (TEXT): Last update timestamp
  - `order_index` (INTEGER): For sorting

- **messages table**:
  - `id` (INTEGER PRIMARY KEY): Auto-increment
  - `chat_id` (TEXT): Foreign key to chats
  - `question` (TEXT): User question
  - `answer` (TEXT): Generated answer
  - `timestamp` (TEXT): Message timestamp
  - `method` (TEXT): RAG method used
  - `citations` (TEXT): JSON array of citations
  - `sub_questions` (TEXT): JSON array of sub-questions
  - `sub_question_details` (TEXT): JSON array with detailed sub-question answers (B1)
  - `execution_trace` (TEXT): JSON array of execution steps (B2)

**Database**: SQLite (`chat_history.db`)

### Models

**Implementation**: [`backend/app/models/`](backend/app/models/)

- **Chat**: Pydantic model for chat data
- **Message**: Pydantic model for message data
- **ChatCreate**: Request model for creating chats
- **QuestionRequest**: Request model for asking questions

## Frontend Architecture

The frontend is built with React, TypeScript, and Tailwind CSS, providing a modern chat interface.

### Components

**Implementation**: [`frontend/src/components/`](frontend/src/components/)

#### ChatInterface (`ChatInterface.tsx`)
- **Features**:
  - Message display with user/assistant bubbles
  - Real-time question input
  - Loading states during answer generation
  - Citation display in messages
  - Execution trace visualization (for B2)
  - Sub-question details (for B1)
- **State**: Current chat, question input, loading state

#### ChatSidebar (`ChatSidebar.tsx`)
- **Features**:
  - List of all chats
  - Create new chat dialog
  - Method selection (B0, B1, B2, B2-NoState)
  - Delete chat functionality
  - Chat title display
- **State**: Chat list, current chat selection

#### MessageBubble (`MessageBubble.tsx`)
- **Features**:
  - User/assistant message styling
  - Citation rendering `[Page X, Section Y]`
  - Sub-question expansion (B1)
  - Execution trace display (B2)
  - Timestamp display

#### PDFUpload (`PDFUpload.tsx`)
- **Features**:
  - File upload interface
  - Drag-and-drop support
  - Upload progress indication
  - Method selection during upload

### State Management

**React Query** ([`frontend/src/hooks/useChat.ts`](frontend/src/hooks/useChat.ts)):
- `useChats()`: Fetch all chats
- `useChatById()`: Fetch specific chat
- `useCreateChat()`: Create new chat
- `useDeleteChat()`: Delete chat
- `useUploadPDF()`: Upload PDF file
- `useAskQuestion()`: Send question to backend

**Chat Context** ([`frontend/src/contexts/ChatContext.tsx`](frontend/src/contexts/ChatContext.tsx)):
- Current chat state
- Update current chat function
- Chat selection management

### API Client

**Implementation**: [`frontend/src/services/api.ts`](frontend/src/services/api.ts)

**Functions**:
- `listChats()`: GET `/api/chat/list`
- `getChat(id)`: GET `/api/chat/{id}`
- `createChat(data)`: POST `/api/chat/new`
- `deleteChat(id)`: DELETE `/api/chat/{id}`
- `uploadPDF(file, chatId, method)`: POST `/api/pdf/upload`
- `askQuestion(chatId, request)`: POST `/api/chat/{chatId}/ask`

**Base URL**: Configurable (default: `http://localhost:8000`)

### Features

- **Real-time Question Answering**: Send questions and receive answers with citations
- **Method Selection**: Choose RAG method (B0, B1, B2, B2-NoState) per chat
- **Citation Display**: Visual rendering of `[Page X, Section Y]` citations
- **Execution Trace**: For B2 method, show sequential sub-question execution
- **Sub-Question Details**: For B1 method, show dimension-based answers
- **Chat History**: Persistent chat history with SQLite backend
- **PDF Upload**: Drag-and-drop PDF upload with processing status

## Extraction & Chunking Specification

### PDF Extraction
- **Method**: PyMuPDF (`pymupdf`) for robust text extraction
- **Quality Gates**: Minimum 100 chars per page, text density checks
- **Output**: Text blocks with page numbers, section headings, position metadata

### Chunking

**Implementation**: [`src/ingestion/chunking.py`](src/ingestion/chunking.py) - `TokenizerChunker`

**Primary Method**: Tokenizer-backed chunking using `tiktoken` (cl100k_base)
- **Chunk Size**: 512-1024 tokens (measured via tokenizer)
- **Overlap**: 100-200 tokens (measured via tokenizer)
- **Encoding**: `cl100k_base` (OpenAI tokenizer)
- **Sentence Boundaries**: Attempts to respect sentence endings when possible
- **Token Counting**: Accurate token counts stored in metadata

**Algorithm Steps:**
1. Encode text using tiktoken
2. Split tokens into chunks of size `chunk_size`
3. Apply overlap between chunks
4. Decode tokens back to text
5. Try to extend to sentence boundary if near chunk end
6. Create `Chunk` objects with metadata (page, section, chunk_id, token_count)

**Fallback**: Section-based chunking with character limits
- Max characters: 2000-4000 chars
- Overlap: 200-400 characters

## Retrieval System

The retrieval system supports multiple strategies for finding relevant document chunks.

### Dense Retrieval (MIPS)

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `BaseRetriever`

**Algorithm:**
- **Method**: Maximum Inner Product Search (MIPS) via ChromaDB
- **Process**:
  1. Embed query using same embedding model as documents
  2. Compute cosine similarity (via inner product) with all document embeddings
  3. Return top-k most similar documents
- **Section Filtering**: Optional filtering by section metadata
- **Section Boosting**: Prioritize documents from preferred sections

**Search Types**:
- `similarity`: Standard similarity search
- `mmr`: Maximum Marginal Relevance (diversity-aware)

### Hybrid Retrieval

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `HybridRetriever`

**Algorithm:**
1. **Dense Retrieval**: Perform vector similarity search (top-k)
2. **BM25 Retrieval**: Perform keyword-based retrieval (top-k)
3. **Ensemble Combination**: Weighted combination of results
   - Default weights: 0.5 (dense) + 0.5 (BM25)
   - Configurable via `dense_weight` parameter
4. **Deduplication**: Remove duplicate documents by chunk_id
5. **Return**: Top-k combined results

**Benefits**: Combines semantic understanding (dense) with exact keyword matching (BM25).

### Per-Sub-Question Retrieval

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `PerSubQuestionRetriever`

**Algorithm:**
1. **Section Mapping**: Map expected evidence type to section names
   - Example: "limitations section" → ["Limitations", "Discussion", "Future Work"]
2. **Filtered Retrieval**: Retrieve with section filter
   - If filter returns < k documents, fall back to unfiltered retrieval
3. **Deduplication**: Combine filtered and unfiltered results, remove duplicates
4. **Return**: Top-k documents

**Section Boosting**: Prioritizes documents from sections relevant to the sub-question's dimension.

## Reranking

**Implementation**: [`src/retrieval/reranker.py`](src/retrieval/reranker.py)

### Cross-Encoder Reranking

**Class**: `CrossEncoderReranker`

**Algorithm:**
1. **Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (sentence-transformers)
2. **Scoring**: For each query-document pair:
   - Concatenate query and document text
   - Pass through cross-encoder model
   - Get relevance score
3. **Sorting**: Sort documents by score (descending)
4. **Return**: Top-k reranked documents

**Advantages**: More accurate than bi-encoder (dense retrieval) as it sees query and document together.

### Cohere Reranking (Optional)

**Class**: `CohereReranker`

**Algorithm:**
1. **API Call**: Send query and document texts to Cohere rerank API
2. **Model**: `rerank-english-v3.0`
3. **Scoring**: Cohere returns relevance scores
4. **Mapping**: Map scores back to documents
5. **Return**: Top-k reranked documents

**Requires**: Cohere API key (`COHERE_API_KEY` environment variable).

## Vector Store

**Implementation**: [`src/retrieval/vector_store.py`](src/retrieval/vector_store.py) - `VectorStore`

### ChromaDB Integration

**Features:**
- **Persistent Storage**: Documents stored on disk in `chroma_db/` directory
- **Collection-per-Chat**: Each chat session has its own collection (`chat_{chat_id}`)
- **Metadata Preservation**: Page numbers, sections, chunk IDs stored with embeddings

### Embedding Providers

**Supported Providers:**
1. **OpenAI** (default):
   - Model: `text-embedding-3-small` (configurable)
   - Implementation: `OpenAIEmbeddings` from LangChain

2. **Ollama** (local):
   - Models: `nomic-embed-text`, `all-minilm`, etc.
   - Base URL: `http://localhost:11434` (configurable)
   - Implementation: `OllamaEmbeddings` from LangChain

3. **Sentence-Transformers** (HuggingFace):
   - Models: `all-MiniLM-L6-v2`, `all-mpnet-base-v2`, etc.
   - Implementation: `HuggingFaceEmbeddings` from LangChain

### Embedding Generation

**Process:**
1. **Batch Processing**: Process documents in batches of 100 (for large documents)
2. **Metadata Extraction**: Extract page, section, chunk_id from Chunk objects
3. **Document Creation**: Create LangChain `Document` objects with metadata
4. **Vector Storage**: Add to ChromaDB collection with automatic persistence

## Answer Generation

The system provides three generation strategies, each optimized for different use cases.

### Baseline Generator

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator`

**Algorithm:**
1. **Retrieval**: Retrieve top-k documents for query
2. **Prompt Construction**: Build citation-aware prompt with context
3. **Generation**: Generate answer using LLM
4. **Citation Extraction**: Extract citations from answer text using regex
   - Pattern: `[Page X, Section Y]`
5. **Fallback**: If no citations found, use source documents as citations

**Prompt Template**: [`CITATION_PROMPT`](src/generation/prompts.py) or `BASELINE_RAG_PROMPT`

### Provenance-Aware Generator

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ProvenanceAwareGenerator`

**Algorithm:**
1. **Multi-Part Handling**: If sub-questions provided:
   - For each sub-question:
     a. Retrieve documents (with section filtering)
     b. Resolve conflicts (if enabled)
     c. Generate structured answer (Claim → Evidence → Citation)
     d. Store dimension answer
2. **Synthesis**: Combine dimension answers into final answer
   - Remove redundancy
   - Prioritize by dimension importance
   - Maximum 250 words, 5-7 key claims
3. **Structured Parsing**: Parse structured format into claim-evidence-citation tuples

**Prompt Template**: [`PARALLEL_SUBQUESTION_PROMPT`](src/generation/prompts.py) for sub-questions, `PARALLEL_SYNTHESIS_PROMPT` for synthesis.

### Executable Decomposition Generator

**Implementation**: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator`

**Algorithm (B2 - with state):**
1. **Sort Sub-Questions**: Order by `order` field
2. **Sequential Execution**:
   - For each sub-question:
     a. Retrieve documents
     b. Build context from:
        - Previous answers (execution state)
        - Current documents
     c. Generate answer using `EXECUTABLE_STEP_PROMPT`
     d. Update execution state
     e. Store in execution trace
3. **Final Synthesis**: Synthesize from execution trace
   - Construct coherent narrative
   - Preserve logical flow
   - Maximum 250 words

**Optional Features:**
- **Insufficiency Detection**: Check if answer is insufficient
- **Retry Logic**: Rephrase question and retry retrieval if insufficient
- **Metadata Computation**: Track compositionality indicators

**Prompt Templates**: [`EXECUTABLE_STEP_PROMPT`](src/generation/prompts.py) (with state), [`EXECUTABLE_SYNTHESIS_PROMPT`](src/generation/prompts.py) (final synthesis).

## Conflict Resolution

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ConflictResolver`

### Conflict Detection

**Algorithm:**
1. **Pairwise Comparison**: Compare all document pairs
2. **Contradiction Detection**: Look for contradictory keywords
   - Negation patterns: "not", "however", "but", "although", "despite", "contrary"
   - Semantic similarity checks (simplified heuristic)

### Resolution Strategy

**Section Precedence Hierarchy:**
1. **Results** / **Experimental Results**: Priority 4 (highest)
2. **Methodology** / **Methods** / **Discussion**: Priority 3
3. **Body**: Priority 2
4. **Abstract** / **Introduction**: Priority 1
5. **Related Work**: Priority 0 (lowest)

**Algorithm:**
1. **Identify Conflicts**: Detect contradictory document pairs
2. **Compare Precedence**: Get section precedence for each document
3. **Select Preferred**: Keep document with higher precedence
4. **Generate Notes**: Create conflict notes explaining resolution
5. **Return**: Resolved documents + conflict notes

**Deterministic**: Same conflicts always resolved the same way.

## Evaluation

Run evaluation:
```bash
python scripts/run_evaluation.py
```

Metrics computed:
- **Attribution Precision**: % of claims where citation actually supports claim
- **Attribution Recall**: % of gold facts with correct citations
- **Completeness**: % of sub-questions/dimensions answered
- **Hallucination Breakdown**: Unsupported-cited vs unsupported-uncited
- **Retrieval Quality**: Hit@k, Recall@k

## Theoretical Foundations

This implementation is grounded in:

- **Lewis et al. (RAG, 2020)**: Probabilistic latent-document model, RAG-Sequence/RAG-Token variants
- **Tan et al. (POSTTEXT, 2023)**: Query Analyzer & Planner (QAP), Provenance-aware Answer Generator (PAG)
- **Zhou et al. (Least-to-Most, 2023)**: Two-stage prompting (decomposition → sequential solving)
- **Press et al. (Self-Ask, 2022)**: Explicit planner format with structured output

## Success Criteria

1. ✅ Baseline RAG works on single paper with citations
2. ✅ Query decomposition produces reasonable sub-questions for multi-part queries
3. ✅ Decomposed RAG shows improved completeness on multi-part questions
4. ✅ Evaluation metrics demonstrate improvement over baseline
5. ✅ System handles missing evidence gracefully ("Not found in paper")
6. ✅ All claims have traceable citations to page/section
7. ✅ Attribution precision >80% (citations actually support claims)
8. ✅ Conflict resolution handles contradictory evidence deterministically

## License

[Your License Here]

## Troubleshooting

### Common Issues

#### 1. API Key Errors

**Problem**: `OpenAI API key not found` or authentication errors.

**Solutions**:
- Verify API key is set: `echo $OPENAI_API_KEY`
- Check `.env` file exists and contains `OPENAI_API_KEY=...`
- For Ollama: Ensure `ollama serve` is running and models are pulled

#### 2. PDF Extraction Fails

**Problem**: PDF upload fails or extracts no text.

**Solutions**:
- Check PDF is not password-protected
- Verify PDF contains actual text (not just images)
- Check `pdf_extraction.min_text_length` in config.yaml (lower if needed)
- Try a different PDF to isolate the issue

#### 3. ChromaDB Errors

**Problem**: `Collection not found` or vector store errors.

**Solutions**:
- Check `chroma_db/` directory exists and is writable
- Verify collection name matches chat ID format (`chat_{uuid}`)
- Try deleting `chroma_db/` and re-uploading PDF (will recreate collections)
- Check disk space (ChromaDB stores embeddings on disk)

#### 4. Frontend Can't Connect to Backend

**Problem**: Frontend shows connection errors.

**Solutions**:
- Verify backend is running: `curl http://localhost:8000/api/health`
- Check CORS settings in `backend/app/main.py`
- Verify frontend API base URL in `frontend/src/services/api.ts`
- Check firewall/network settings

#### 5. LLM Generation Fails

**Problem**: Answers are empty or generation errors occur.

**Solutions**:
- Check LLM provider is correctly configured in `config.yaml`
- Verify model name is valid (e.g., `gpt-4` not `gpt4`)
- Check API rate limits (OpenAI has rate limits)
- For Ollama: Ensure model is pulled and server is running
- Check temperature setting (0.0 recommended for deterministic results)

#### 6. Reranking Errors

**Problem**: Reranking fails or takes too long.

**Solutions**:
- Verify `sentence-transformers` is installed: `pip install sentence-transformers`
- Check model downloads correctly on first use
- Disable reranking if not needed: `reranking.enabled: false` in config.yaml
- For Cohere: Verify `COHERE_API_KEY` is set

#### 7. Decomposition Returns Empty Sub-Questions

**Problem**: Query decomposition fails or returns no sub-questions.

**Solutions**:
- Check `decomposition.use_fallback: true` in config.yaml (enables rule-based fallback)
- Verify decomposition model is accessible
- Check query is not too short or ambiguous
- Review decomposition output in debug mode

#### 8. Citations Not Appearing

**Problem**: Answers don't include citations.

**Solutions**:
- Check prompt template includes citation instructions
- Verify retrieved documents have page/section metadata
- Check citation extraction regex in `BaselineGenerator._extract_citations()`
- Ensure answer format matches citation pattern `[Page X, Section Y]`

#### 9. Database Errors

**Problem**: Chat history not saving or SQLite errors.

**Solutions**:
- Check `chat_history.db` file permissions
- Verify SQLite is installed: `python -c "import sqlite3"`
- Check disk space
- Try deleting `chat_history.db` to recreate (will lose history)

#### 10. Frontend Build Errors

**Problem**: `npm install` fails or build errors.

**Solutions**:
- Clear node_modules: `rm -rf node_modules package-lock.json && npm install`
- Check Node.js version: `node --version` (should be 16+)
- Update npm: `npm install -g npm@latest`
- Check for conflicting dependencies

### Debug Mode

Enable debug logging:

```bash
export RAG_DEBUG=1
python index.py <pdf_path> "<question>"
```

This prints:
- Retrieved chunks for each sub-question
- Decomposition results
- Execution trace details

### Performance Issues

**Slow Retrieval**:
- Reduce `retrieval.top_k` in config.yaml
- Disable reranking if not needed
- Use smaller embedding models

**Slow Generation**:
- Use faster LLM models (e.g., `gpt-3.5-turbo` instead of `gpt-4`)
- Reduce chunk size (fewer tokens per chunk)
- Disable conflict resolution if not needed

**Memory Issues**:
- Process PDFs in smaller batches
- Clear old ChromaDB collections
- Use smaller embedding models

### Getting Help

1. Check logs: Backend logs to console, frontend logs to browser console
2. Review configuration: Verify `config.yaml` settings
3. Test components individually:
   - Test PDF extraction: `python -c "from src.ingestion.pdf_extractor import PDFExtractor; ..."`
   - Test retrieval: Use CLI demo with `--mode baseline`
   - Test decomposition: Check decomposition output

## References

- Lewis, P., et al. (2020). "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks." NeurIPS 2020.
- Tan, B., et al. (2023). "POSTTEXT: Planning, Organizing, and Searching over Text."
- Zhou, D., et al. (2023). "Least-to-Most Prompting Enables Complex Reasoning in Large Language Models."
- Press, O., et al. (2022). "Measuring and Narrowing the Compositionality Gap in Language Models."

