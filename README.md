# RAG + Query Decomposition for Academic Paper QA

A complete RAG system with query decomposition for answering questions about academic papers, grounded in established research (Lewis et al. RAG, Tan et al. POSTTEXT, Zhou et al. Least-to-Most, Press et al. Self-Ask).

**📖 For detailed explanation of how the system works and model selection, see [HOW_IT_WORKS.md](HOW_IT_WORKS.md)**

**🔄 Need to switch between OpenAI and Ollama? See [PROVIDER_GUIDE.md](PROVIDER_GUIDE.md)**

**🦙 Want to run completely offline with Ollama only? See [OLLAMA_ONLY_SETUP.md](OLLAMA_ONLY_SETUP.md)**

## Architecture

```mermaid
flowchart TD
    PDF[PDF Papers] --> Extract[PDF Extraction]
    Extract --> Chunk[Chunking Strategy]
    Chunk --> Embed[Embeddings]
    Embed --> VectorStore[Vector Store]
    
    Query[User Query] --> Decompose[Query Decomposition]
    Decompose --> SubQ1[Sub-Question 1]
    Decompose --> SubQ2[Sub-Question 2]
    Decompose --> SubQ3[Sub-Question N]
    
    SubQ1 --> Retrieve1[Retrieve Top-K]
    SubQ2 --> Retrieve2[Retrieve Top-K]
    SubQ3 --> RetrieveN[Retrieve Top-K]
    
    Retrieve1 --> Rerank[Reranking]
    Retrieve2 --> Rerank
    RetrieveN --> Rerank
    
    Rerank --> Fusion[Evidence Fusion]
    Fusion --> Generate[Answer Generation]
    Generate --> Answer[Structured Answer with Citations]
    
    VectorStore --> Retrieve1
    VectorStore --> Retrieve2
    VectorStore --> RetrieveN
```

## Features

- **Baseline RAG**: Standard retrieval-augmented generation with citations
- **Query Decomposition**: LLM-based decomposition into dimension-tagged sub-questions (Self-Ask/Least-to-Most format)
- **Multi-evidence Retrieval**: RAG-Token rationale for multi-part questions
- **Provenance-aware Generation**: POSTTEXT PAG structure with claim → evidence → citation mapping
- **Conflict Resolution**: Deterministic merge policy for contradictory evidence
- **Hybrid Retrieval**: Dense + BM25 ensemble retrieval
- **Reranking**: Cross-encoder reranking (sentence-transformers)
- **Accurate Evaluation**: Attribution precision, completeness, hallucination breakdown

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd AI-Researcher
```

2. Install dependencies (latest versions):
```bash
# Option 1: Install from requirements.txt
pip install --upgrade -r requirements.txt

# Option 2: Use installation script
chmod +x install.sh
./install.sh

# Option 3: Manual install (see INSTALL.md for details)
pip install --upgrade langchain langchain-core langchain-community langchain-openai langchain-chroma
```

3. Set up environment variables:
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your API keys
# For OpenAI:
OPENAI_API_KEY=your-openai-api-key-here

# Or use environment variables directly:
export OPENAI_API_KEY="your-api-key"
```

   Or install and run Ollama for local LLMs:
```bash
# Install Ollama from https://ollama.ai
# Then pull a model:
ollama pull llama2
# or
ollama pull mistral
```

## Configuration

Edit `config.yaml` to configure:
- LLM provider and models (OpenAI or Ollama)
- Chunking parameters (tokenizer-backed or section-based)
- Retrieval settings (top-k, hybrid retrieval, reranking)
- Decomposition settings
- Evaluation settings

### Using Ollama (Local LLMs)

1. Install Ollama from https://ollama.ai
2. Pull a model: `ollama pull llama2` (or `mistral`, `llama3`, etc.)
3. Update `config.yaml`:
```yaml
llm:
  provider: "ollama"
  generation_model: "llama2"  # or "mistral", "llama3", etc.

ollama:
  base_url: "http://localhost:11434"
```
4. Make sure Ollama is running: `ollama serve`

## Usage

### CLI Demo

```bash
python index.py <pdf_path> "<question>" [--mode baseline|decomposed|both]
```

Example:
```bash
python index.py data/papers/paper.pdf "What are the main contributions and limitations?" --mode both
```

### Streamlit Demo

```bash
streamlit run demo.py
```

Upload a PDF and ask questions interactively.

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
├── notebooks/              # Error analysis notebook
├── config.yaml             # Configuration file
└── requirements.txt        # Dependencies
```

## Extraction & Chunking Specification

### PDF Extraction
- **Method**: PyMuPDF (`pymupdf`) for robust text extraction
- **Quality Gates**: Minimum 100 chars per page, text density checks
- **Output**: Text blocks with page numbers, section headings, position metadata

### Chunking
- **Primary Method**: Tokenizer-backed chunking using `tiktoken` (cl100k_base)
  - Chunk size: 512-1024 tokens (measured via tokenizer)
  - Overlap: 100-200 tokens (measured via tokenizer)
  - Respects sentence boundaries when possible
- **Fallback**: Section-based chunking with character limits
  - Max characters: 2000-4000 chars
  - Overlap: 200-400 characters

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

## References

- Lewis, P., et al. (2020). "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks." NeurIPS 2020.
- Tan, B., et al. (2023). "POSTTEXT: Planning, Organizing, and Searching over Text."
- Zhou, D., et al. (2023). "Least-to-Most Prompting Enables Complex Reasoning in Large Language Models."
- Press, O., et al. (2022). "Measuring and Narrowing the Compositionality Gap in Language Models."

