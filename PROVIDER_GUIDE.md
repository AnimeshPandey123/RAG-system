# Provider Guide: OpenAI vs Ollama

This system supports both **OpenAI** and **Ollama** providers. Here's how to use each:

## Quick Switch

Use the helper script to switch providers:

```bash
# Switch to OpenAI
python switch_provider.py openai

# Switch to OpenAI with specific model
python switch_provider.py openai gpt-4

# Switch to Ollama
python switch_provider.py ollama

# Switch to Ollama with specific model
python switch_provider.py ollama llama2
```

## OpenAI Setup

### 1. Set API Key

Add your OpenAI API key to `.env` file:
```bash
OPENAI_API_KEY=sk-your-key-here
```

Or export it:
```bash
export OPENAI_API_KEY=sk-your-key-here
```

### 2. Configure in config.yaml

```yaml
llm:
  provider: "openai"
  generation_model: "gpt-3.5-turbo"  # or "gpt-4", "gpt-4-turbo-preview"
  temperature: 0.7

embeddings:
  provider: "openai"
  model: "text-embedding-3-small"
```

### 3. Run

```bash
python index.py data/papers/paper.pdf "Your question"
```

## Ollama Setup

### 1. Install and Start Ollama

```bash
# Install Ollama (if not installed)
# Visit: https://ollama.ai

# Start Ollama server
ollama serve

# Pull a model (in another terminal)
ollama pull gemma3:latest
# or
ollama pull llama2
ollama pull mistral
```

### 2. Configure in config.yaml

```yaml
llm:
  provider: "ollama"
  generation_model: "gemma3:latest"  # or "llama2", "mistral", etc.
  temperature: 0.7

ollama:
  base_url: "http://localhost:11434"

embeddings:
  provider: "sentence-transformers"  # Local embeddings (no API needed)
  model: "all-MiniLM-L6-v2"
```

### 3. Run

```bash
python index.py data/papers/paper.pdf "Your question"
```

## Comparison

| Feature | OpenAI | Ollama |
|---------|---------|--------|
| **Setup** | API key required | Local installation |
| **Cost** | Pay per use | Free (local) |
| **Speed** | Fast (cloud) | Depends on hardware |
| **Privacy** | Data sent to OpenAI | Fully local |
| **Models** | GPT-3.5, GPT-4 | llama2, mistral, gemma3, etc. |
| **Embeddings** | text-embedding-3-small | sentence-transformers (local) |

## Recommended Models

### OpenAI
- **gpt-3.5-turbo**: Fast, cost-effective
- **gpt-4**: Best quality, slower, more expensive
- **gpt-4-turbo-preview**: Latest GPT-4 variant

### Ollama
- **gemma3:latest**: Good balance (4.3B params)
- **llama2**: Popular, well-tested (7B params)
- **mistral**: Fast and efficient (7B params)
- **llama3**: Latest Llama model (8B params)

## Troubleshooting

### OpenAI Issues

**Error: OPENAI_API_KEY not set**
- Make sure `.env` file exists with `OPENAI_API_KEY=your-key`
- Or export: `export OPENAI_API_KEY=your-key`

**Error: API rate limit**
- You've hit OpenAI's rate limit
- Wait a bit or upgrade your plan
- Consider using Ollama for testing

### Ollama Issues

**Error: Connection refused**
- Make sure Ollama server is running: `ollama serve`
- Check base_url in config.yaml matches your Ollama server

**Error: Model not found**
- Pull the model first: `ollama pull <model-name>`
- Check available models: `ollama list`

## Testing Both Providers

```bash
# Test OpenAI
python switch_provider.py openai
python index.py data/papers/paper.pdf "Test question" --mode baseline

# Test Ollama
python switch_provider.py ollama
python index.py data/papers/paper.pdf "Test question" --mode baseline
```

## Notes

- The system automatically loads `.env` file for API keys
- Embeddings are automatically configured based on provider
- You can mix providers (e.g., OpenAI LLM + local embeddings) by editing config.yaml manually
- For production, OpenAI is recommended for best quality
- For privacy-sensitive data, Ollama is recommended


