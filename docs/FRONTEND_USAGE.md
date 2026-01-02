# Frontend Usage Guide

## Overview

The updated Streamlit frontend now supports all 4 RAG methods with PDF upload and custom question input.

## Available Methods

### B0 - Standard RAG
Traditional approach - retrieves documents and generates answer directly without decomposition.

**Use when:**
- Simple factual questions
- Single-aspect queries
- Quick answers needed

### B1 - Parallel Decomposition
Breaks question into sub-questions, retrieves for each in parallel, then combines the answers.

**Use when:**
- Multi-part questions
- Questions spanning multiple dimensions (e.g., "What are the contributions AND limitations?")
- Need to see dimension-specific answers

### B2 - Executable Decomposition (with state)
Sequential execution where later sub-questions can see earlier answers. This is the key innovation of the system.

**Use when:**
- Questions with dependencies between parts
- Complex reasoning tasks
- Questions requiring context from previous answers
- "Least-to-Most" style prompting is beneficial

### B2-NoState - Sequential (no state)
Sequential execution but sub-questions DON'T see previous answers. This is an ablation baseline.

**Use when:**
- Comparing with B2 to understand the impact of state passing
- Testing compositionality gaps

## How to Use

### 1. Start the Application

```bash
streamlit run demo.py
```

### 2. Configure Settings (Sidebar)

#### Select RAG Method
- Choose from the 4 methods: B0, B1, B2, or B2-NoState
- Hover over the help icon (?) to see detailed descriptions

#### LLM Provider
- **OpenAI**: Requires `OPENAI_API_KEY` in `.env` file
- **Ollama**: Requires Ollama running locally (default: http://localhost:11434)

The app will automatically check if Ollama is running and show connection status.

#### Advanced Options
- **Use Hybrid Retrieval**: Combines dense and sparse retrieval (experimental)
- **Use Reranking**: Reranks retrieved chunks for better relevance (experimental)

### 3. Upload PDF

Click "Choose a PDF file" and select your academic paper. The system will:
- Extract text from the PDF
- Chunk it into manageable pieces
- Create embeddings and store in vector database
- Show the number of chunks created

**Note:** The PDF is cached, so you won't need to re-upload it if you ask multiple questions.

### 4. Ask Your Question

- Enter your question in the text area
- You can ask multi-part questions like:
  - "What are the main contributions of this paper and what are its limitations?"
  - "What methodology was used and what were the key results?"
  - "What problem does this paper address and how is it solved?"

- Click the **"Generate Answer"** button

### 5. View Results

Each method provides different views:

#### B0 - Standard RAG
- **Answer**: Direct answer from the model
- **Citations**: References to pages and sections
- **Retrieved Chunks**: Top retrieved document chunks

#### B1 - Parallel Decomposition
- **Sub-Questions**: How the query was decomposed
- **Answer**: Final synthesized answer
- **Dimension Answers**: Answers for each dimension separately

#### B2 & B2-NoState
- **Execution Plan**: Ordered list of sub-questions
- **Answer**: Final synthesized answer
- **Execution Trace**: Step-by-step answers showing how the reasoning progressed
- **Metadata**: Statistics about execution (compositionality gaps, citations, etc.)

## Example Questions

### Simple Questions (use B0)
- "What is the main contribution of this paper?"
- "What datasets were used?"
- "What is the accuracy reported?"

### Multi-Part Questions (use B1 or B2)
- "What are the key contributions and limitations of this approach?"
- "What methodology was used and what were the main results?"
- "What problem does this paper address, what solution is proposed, and what are the limitations?"

### Complex/Compositional Questions (use B2)
- "Given the methodology described, what specific results were achieved and how do they compare to baselines?"
- "What are the novel contributions compared to related work and what experimental evidence supports their effectiveness?"

## Troubleshooting

### PDF Processing Fails
- Ensure the PDF is a valid academic paper
- Check that it contains extractable text (not just images)
- Try a different PDF if issues persist

### LLM Connection Errors
- **OpenAI**: Verify `OPENAI_API_KEY` is set in `.env` file
- **Ollama**: Ensure Ollama is running (`ollama serve`)
- Check your internet connection

### Slow Response Times
- First query is slower (processing PDF + embeddings)
- Subsequent queries use cached embeddings
- B2 methods are slower than B0 (sequential execution)
- Consider using smaller models with Ollama for faster responses

### Empty or Poor Answers
- Try rephrasing your question
- Ensure the question is about the uploaded paper
- Check if the PDF was processed correctly (view number of chunks)
- Try a different RAG method

## Configuration

Edit `config.yaml` to customize:
- Model selection (generation, decomposition, attribution)
- Chunk sizes and overlap
- Retrieval parameters (top_k, section boosting)
- Temperature and other LLM parameters

## Advanced Features

### Debug Mode
Set environment variable to see detailed retrieval information:
```bash
export RAG_DEBUG=1
streamlit run demo.py
```

### Custom Prompts
Edit prompt templates in:
- `src/generation/prompts.py` - Generation prompts
- `src/decomposition/planner.py` - Decomposition prompts

## Performance Tips

1. **Use B0 for simple questions** - Much faster
2. **Use B1 for multi-part questions** - Good balance of speed and accuracy
3. **Use B2 for complex compositional questions** - Best quality but slower
4. **Cache your PDFs** - Keep the same PDF uploaded for multiple questions
5. **Use Ollama for development** - Faster iteration without API costs

## System Requirements

- Python 3.8+
- 4GB+ RAM (for embeddings)
- Internet connection (for OpenAI) or local Ollama
- Disk space for vector database (~100MB per large paper)

