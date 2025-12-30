# Quick Start Guide

## Activate Virtual Environment

```bash
source .venv/bin/activate
```

## Run Commands

### Basic Usage
```bash
python index.py <pdf-path> "<your question>"
```

### Examples
```bash
# Run with both baseline and decomposed RAG
python index.py data/papers/paper.pdf "What are the main contributions and limitations?" --mode both

# Run only baseline
python index.py data/papers/paper.pdf "What dataset was used?" --mode baseline

# Run only decomposed
python index.py data/papers/paper.pdf "What are the contributions and limitations?" --mode decomposed

# Skip PDF processing (use existing vector store)
python index.py data/papers/paper.pdf "Your question" --skip-processing
```

### Streamlit Demo
```bash
streamlit run demo.py
```

## Current Setup (from config.yaml)

- **Provider**: Ollama
- **Model**: gemma3:latest
- **Temperature**: 0.7

Make sure Ollama is running:
```bash
ollama serve
```

And models are pulled:
```bash
ollama pull gemma2  # or gemma3:latest
ollama pull nomic-embed-text  # For embeddings
```

## Installed Versions

- LangChain: 1.2.0
- ChromaDB: 1.4.0
- All dependencies: Latest versions


