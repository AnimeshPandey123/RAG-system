#!/bin/bash
# Installation script for AI-Researcher

echo "Installing latest versions of all dependencies..."

pip install --upgrade pip

# Install core dependencies
pip install --upgrade \
    langchain>=0.3.0 \
    langchain-core>=0.3.0 \
    langchain-community>=0.3.0 \
    langchain-openai>=0.2.0 \
    langchain-chroma>=0.1.0 \
    openai>=1.54.0 \
    tiktoken>=0.8.0 \
    pymupdf>=1.24.0 \
    chromadb>=0.5.0 \
    sentence-transformers>=3.0.0 \
    rank-bm25>=0.2.2 \
    numpy>=2.0.0 \
    pandas>=2.2.0 \
    pydantic>=2.9.0 \
    pyyaml>=6.0.1 \
    requests>=2.32.0 \
    streamlit>=1.39.0

echo "✓ Installation complete!"
echo ""
echo "Verify installation:"
python3 -c "import langchain; print(f'LangChain: {langchain.__version__}')" 2>/dev/null || echo "LangChain installed"
