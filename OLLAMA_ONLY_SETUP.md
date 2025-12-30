# Running with Ollama Only (No OpenAI Required)

Yes, the system can run **completely offline** using only Ollama! Here's how to set it up.

## Quick Setup

### 1. Install Ollama
```bash
# Visit https://ollama.ai and install Ollama
# Or on macOS:
brew install ollama

# Start Ollama server
ollama serve
```

### 2. Pull Required Models

You need:
- **LLM model** for generation/decomposition (e.g., `llama2`, `mistral`, `llama3`, `gemma2`)
- **Embedding model** for vector search (e.g., `nomic-embed-text`)

```bash
# Pull LLM model (choose one)
ollama pull llama2
# or
ollama pull mistral
# or
ollama pull llama3
# or
ollama pull gemma2

# Pull embedding model (required for vector search)
ollama pull nomic-embed-text
```

### 3. Update config.yaml

```yaml
# LLM Settings
llm:
  provider: "ollama"
  generation_model: "llama2"  # or "mistral", "llama3", "gemma2", etc.
  decomposition_model: "llama2"
  attribution_model: "llama2"
  temperature: 0.0

# Ollama Settings
ollama:
  base_url: "http://localhost:11434"

# Embedding Configuration
embeddings:
  provider: "ollama"  # Use Ollama for embeddings
  model: "nomic-embed-text"  # Ollama embedding model
```

### 4. Run the System

```bash
python index.py paper.pdf "What are the contributions?" --mode both
```

**No OpenAI API key needed!** Everything runs locally.

## Alternative: Use Sentence-Transformers (No Ollama Embeddings)

If you prefer not to use Ollama for embeddings, you can use sentence-transformers instead:

### 1. Install sentence-transformers
```bash
pip install sentence-transformers
```

### 2. Update config.yaml
```yaml
# LLM Settings
llm:
  provider: "ollama"
  generation_model: "llama2"
  # ...

# Embedding Configuration
embeddings:
  provider: "sentence-transformers"  # Use local embeddings
  model: "all-MiniLM-L6-v2"  # Popular, fast model
```

### 3. Run
```bash
python index.py paper.pdf "What are the contributions?"
```

## Available Ollama Embedding Models

Popular embedding models for Ollama:
- `nomic-embed-text` (recommended, good quality)
- `all-minilm` (smaller, faster)

Pull with:
```bash
ollama pull nomic-embed-text
ollama pull all-minilm
```

## Available Sentence-Transformer Models

Popular models (no download needed, auto-downloads on first use):
- `all-MiniLM-L6-v2` (fast, 80MB)
- `all-mpnet-base-v2` (better quality, 420MB)
- `sentence-transformers/all-MiniLM-L6-v2` (explicit path)

## Complete Ollama-Only Configuration Example

```yaml
# LLM Settings
llm:
  provider: "ollama"
  generation_model: "llama2"
  decomposition_model: "llama2"
  attribution_model: "llama2"
  temperature: 0.0

# Ollama Settings
ollama:
  base_url: "http://localhost:11434"

# Embedding Configuration
embeddings:
  provider: "ollama"
  model: "nomic-embed-text"

# Rest of config stays the same...
```

## Benefits of Ollama-Only Mode

✅ **Complete Privacy**: No data sent to external APIs  
✅ **No API Costs**: Free to run  
✅ **Offline Capable**: Works without internet  
✅ **Full Control**: You control the models and versions  
✅ **Fast Local**: No network latency  

## Performance Tips

1. **Use smaller models for faster inference:**
   - LLM: `phi`, `gemma2:2b` (smaller, faster)
   - Embeddings: `all-minilm` (faster than `nomic-embed-text`)

2. **Use GPU if available:**
   - Ollama automatically uses GPU if available
   - Check: `ollama show llama2` (shows GPU usage)

3. **For better quality:**
   - LLM: `llama3:70b`, `mistral:7b`
   - Embeddings: `nomic-embed-text`

## Troubleshooting

**Issue**: "Could not connect to Ollama"
- Make sure `ollama serve` is running
- Check `base_url` in config matches your Ollama server

**Issue**: "Model not found"
- Pull the model: `ollama pull <model-name>`
- List available: `ollama list`

**Issue**: "Embedding model not found"
- For Ollama: `ollama pull nomic-embed-text`
- For sentence-transformers: Model auto-downloads on first use

## Summary

✅ **Yes, you can run with only Ollama!**

Just set:
- `llm.provider: "ollama"`
- `embeddings.provider: "ollama"` (or `"sentence-transformers"`)

No OpenAI API key needed! 🎉


