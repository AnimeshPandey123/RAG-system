# Installation Guide

## Quick Install

```bash
# Install all dependencies with latest versions
pip install --upgrade -r requirements.txt
```

## Latest Versions Installed

- **LangChain**: >=0.3.0 (latest)
- **LangChain Core**: >=0.3.0
- **LangChain Community**: >=0.3.0
- **LangChain OpenAI**: >=0.2.0
- **LangChain Chroma**: >=0.1.0
- **OpenAI**: >=1.54.0
- **ChromaDB**: >=0.5.0
- **Sentence Transformers**: >=3.0.0
- **PyMuPDF**: >=1.24.0
- **And more...**

## Verify Installation

```bash
python -c "import langchain; print(f'LangChain version: {langchain.__version__}')"
python -c "from langchain_chroma import Chroma; print('✓ ChromaDB integration OK')"
python -c "from langchain_openai import ChatOpenAI; print('✓ OpenAI integration OK')"
python -c "from langchain_community.chat_models import ChatOllama; print('✓ Ollama integration OK')"
```

## Troubleshooting

If you get import errors:
```bash
# Upgrade all LangChain packages
pip install --upgrade langchain langchain-core langchain-community langchain-openai langchain-chroma

# Or reinstall everything
pip install --force-reinstall -r requirements.txt
```


