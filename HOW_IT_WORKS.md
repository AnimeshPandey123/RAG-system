# How the System Works & Model Selection

## System Architecture Flow

```
1. PDF Upload/Input
   ↓
2. PDF Extraction (PyMuPDF)
   - Extracts text with page numbers, sections
   - Quality gates (min text length, density checks)
   ↓
3. Chunking (Tokenizer-backed)
   - Splits text into 512-1024 token chunks
   - Tracks metadata: paper_id, page, section, chunk_id
   ↓
4. Embedding & Vector Store
   - Embeds chunks using OpenAI embeddings
   - Stores in ChromaDB vector database
   ↓
5. Query Processing
   ├─→ Baseline RAG: Direct retrieval + generation
   └─→ Decomposed RAG:
       ├─→ Query Decomposition (LLM-based)
       │   └─→ Breaks query into sub-questions with dimensions
       ├─→ Per-Sub-Question Retrieval
       │   └─→ Retrieves relevant chunks for each sub-question
       ├─→ Evidence Fusion
       │   └─→ Deduplicates and organizes by dimension
       ├─→ Conflict Resolution
       │   └─→ Resolves contradictory evidence
       └─→ Structured Generation
           └─→ Produces answer with claim → evidence → citation
```

## Model Selection System

The system uses a **Factory Pattern** to create LLMs from different providers. Here's how it works:

### 1. Configuration Hierarchy

Models are selected based on this priority:

```
config.yaml → Environment Variables → Defaults
```

**Configuration File (`config.yaml`):**
```yaml
llm:
  provider: "openai"  # or "ollama"
  generation_model: "gpt-4"
  decomposition_model: "gpt-4"
  attribution_model: "gpt-4"
  temperature: 0.0
```

**Environment Variables (`.env` or shell):**
```bash
OPENAI_API_KEY=your-key-here
COHERE_API_KEY=your-key-here  # Optional
```

### 2. Model Selection Logic

The `create_llm_from_config()` function in `src/utils/llm_factory.py` determines which model to use:

```python
# Step 1: Get provider from config
provider = config.get("llm", {}).get("provider", "openai")

# Step 2: Select model based on task type
if llm_type == "generation":
    model = config.get("generation_model", "gpt-4")
elif llm_type == "decomposition":
    model = config.get("decomposition_model", "gpt-4")
elif llm_type == "attribution":
    model = config.get("attribution_model", "gpt-4")

# Step 3: Create appropriate LLM instance
if provider == "openai":
    return ChatOpenAI(model=model, api_key=api_key)
elif provider == "ollama":
    return ChatOllama(model=model, base_url=base_url)
```

### 3. Different Models for Different Tasks

The system can use **different models** for different tasks:

| Task | Config Key | Default | Purpose |
|------|-----------|---------|---------|
| Answer Generation | `generation_model` | `gpt-4` | Generate final answers |
| Query Decomposition | `decomposition_model` | `gpt-4` | Break queries into sub-questions |
| Attribution Checking | `attribution_model` | `generation_model` | Verify citations support claims |

**Example:** You could use GPT-4 for generation but GPT-3.5 for decomposition to save costs:
```yaml
llm:
  provider: "openai"
  generation_model: "gpt-4"        # Best quality for answers
  decomposition_model: "gpt-3.5-turbo"  # Cheaper for decomposition
```

### 4. Provider Selection

#### OpenAI Provider
```yaml
llm:
  provider: "openai"
  generation_model: "gpt-4"  # or "gpt-3.5-turbo"
```

**Requirements:**
- `OPENAI_API_KEY` environment variable
- Internet connection
- OpenAI API access

**Models Available:**
- `gpt-4`, `gpt-4-turbo-preview`
- `gpt-3.5-turbo`
- `gpt-3.5-turbo-16k`

#### Ollama Provider (Local LLMs)
```yaml
llm:
  provider: "ollama"
  generation_model: "llama2"  # or "mistral", "llama3", etc.

ollama:
  base_url: "http://localhost:11434"
```

**Requirements:**
- Ollama installed (https://ollama.ai)
- Model pulled: `ollama pull llama2`
- Ollama server running: `ollama serve`

**Models Available:**
- `llama2`, `llama2:13b`, `llama2:70b`
- `mistral`, `mistral:7b`
- `llama3`, `llama3:8b`, `llama3:70b`
- `codellama`, `phi`, `neural-chat`, etc.

### 5. How Components Use Models

#### Baseline Generator
```python
# In index.py or demo.py
generator = BaselineGenerator(
    retriever.retriever,
    config=config  # Passes entire config
)
# Internally calls: create_llm_from_config(config, llm_type="generation")
```

#### Query Planner
```python
planner = QueryPlanner(
    config=config
)
# Internally calls: create_llm_from_config(config, llm_type="decomposition")
```

#### Attribution Checker
```python
checker = AttributionChecker(
    method="llm-based",
    config=config
)
# Internally calls: create_llm_from_config(config, llm_type="attribution")
```

## Example Configurations

### Configuration 1: OpenAI (Production)
```yaml
llm:
  provider: "openai"
  generation_model: "gpt-4"
  decomposition_model: "gpt-4"
  temperature: 0.0
```
```bash
export OPENAI_API_KEY="sk-..."
```

### Configuration 2: Ollama (Local, Privacy-Focused)
```yaml
llm:
  provider: "ollama"
  generation_model: "llama3"
  decomposition_model: "mistral"
  temperature: 0.0

ollama:
  base_url: "http://localhost:11434"
```
```bash
ollama pull llama3
ollama pull mistral
ollama serve
```

### Configuration 3: Mixed (Cost Optimization)
```yaml
llm:
  provider: "openai"
  generation_model: "gpt-4"           # Best for final answers
  decomposition_model: "gpt-3.5-turbo" # Cheaper for decomposition
  attribution_model: "gpt-3.5-turbo"  # Cheaper for checking
  temperature: 0.0
```

### Configuration 4: Development (Fast Iteration)
```yaml
llm:
  provider: "ollama"
  generation_model: "phi"  # Small, fast model
  decomposition_model: "phi"
  temperature: 0.0
```

## Runtime Model Selection

When you run the system:

1. **Config Loading**: `index.py` loads `config.yaml`
2. **Provider Check**: Determines if using OpenAI or Ollama
3. **API Key Validation**: Checks for required API keys
4. **Model Creation**: Factory creates appropriate LLM instances
5. **Task Execution**: Each component uses its designated model

## Code Flow Example

```python
# 1. Load config
config = load_config("config.yaml")
# config = {
#   "llm": {
#     "provider": "openai",
#     "generation_model": "gpt-4"
#   }
# }

# 2. Create generator (uses factory)
generator = BaselineGenerator(
    retriever,
    config=config
)

# 3. Factory creates LLM
# Inside BaselineGenerator.__init__:
#   self.llm = create_llm_from_config(config, llm_type="generation")
#   → provider = "openai"
#   → model = "gpt-4"
#   → returns ChatOpenAI(model="gpt-4", api_key=...)

# 4. Generate answer
result = generator.generate(question)
# Uses self.llm (ChatOpenAI instance) to generate
```

## Switching Providers

To switch from OpenAI to Ollama:

1. **Update config.yaml:**
   ```yaml
   llm:
     provider: "ollama"
     generation_model: "llama2"
   ```

2. **Ensure Ollama is running:**
   ```bash
   ollama serve
   ```

3. **Run as normal:**
   ```bash
   python index.py paper.pdf "What are the contributions?"
   ```

The system automatically detects the provider change and uses Ollama instead of OpenAI - **no code changes needed!**

## Summary

- **Model Selection**: Determined by `config.yaml` → `llm.provider` and task-specific model keys
- **Factory Pattern**: `llm_factory.py` creates the right LLM instance based on provider
- **Flexibility**: Can use different models for different tasks (generation, decomposition, attribution)
- **Provider Agnostic**: Same code works with OpenAI or Ollama - just change config
- **Environment Variables**: API keys loaded from `.env` or environment
- **Runtime Detection**: System checks provider and validates setup before running

