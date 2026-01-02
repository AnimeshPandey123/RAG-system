# Frontend Update Summary

## What Changed

### Updated File
- `demo.py` - Streamlit frontend with support for all 4 RAG methods

### New Features

1. **All 4 Methods Available**
   - ✅ B0 - Standard RAG (traditional approach)
   - ✅ B1 - Parallel Decomposition (breaks into sub-questions, parallel retrieval)
   - ✅ B2 - Executable Decomposition (sequential with state passing)
   - ✅ B2-NoState - Sequential without state (ablation baseline)

2. **Enhanced UI/UX**
   - Radio buttons with method descriptions
   - Help tooltips explaining each method
   - Better visual feedback with emojis and status indicators
   - Expandable sections for:
     - Sub-questions/execution plan
     - Execution trace (for B2 methods)
     - Citations and retrieved chunks
     - Metadata and statistics
     - Error details (when errors occur)

3. **Improved Question Input**
   - Text area instead of single-line input (better for long questions)
   - Placeholder text with example questions
   - "Generate Answer" button for explicit submission

4. **Better Error Handling**
   - Detailed error messages with traceback
   - Graceful fallbacks
   - Connection status for Ollama

5. **Method-Specific Views**
   - Each method shows relevant information
   - B1 shows dimension-specific answers
   - B2/B2-NoState show execution trace with step-by-step reasoning
   - Metadata shows compositionality gaps and statistics

## Quick Start

### 1. Install Dependencies (if not already done)

```bash
pip install streamlit pyyaml python-dotenv
```

### 2. Set Up Environment

Create a `.env` file with your API key (for OpenAI):
```bash
OPENAI_API_KEY=your-key-here
```

Or use Ollama (no API key needed):
```bash
# Start Ollama
ollama serve

# Pull a model
ollama pull llama2
```

### 3. Run the Application

```bash
streamlit run demo.py
```

### 4. Use the Application

1. **Select Method** (sidebar): Choose from B0, B1, B2, or B2-NoState
2. **Select Provider** (sidebar): Choose OpenAI or Ollama
3. **Upload PDF**: Click "Choose a PDF file" and select your paper
4. **Ask Question**: Enter your question in the text area
5. **Generate Answer**: Click the button to get your answer

## Example Workflow

### For B0 (Quick Answers)
```
1. Select "B0 - Standard RAG"
2. Upload: paper.pdf
3. Question: "What is the main contribution?"
4. Click "Generate Answer"
5. View: Direct answer with citations
```

### For B1 (Multi-Part Questions)
```
1. Select "B1 - Parallel Decomposition"
2. Upload: paper.pdf
3. Question: "What are the contributions and limitations?"
4. Click "Generate Answer"
5. View: 
   - Sub-questions by dimension
   - Dimension-specific answers
   - Final synthesized answer
```

### For B2 (Complex Reasoning)
```
1. Select "B2 - Executable Decomposition (with state)"
2. Upload: paper.pdf
3. Question: "What problem is addressed, how is it solved, and what are the results?"
4. Click "Generate Answer"
5. View:
   - Execution plan (ordered sub-questions)
   - Execution trace (step-by-step answers)
   - Final synthesized answer
   - Metadata (compositionality info)
```

## Method Selection Guide

| Question Type | Recommended Method | Why |
|---------------|-------------------|-----|
| Simple factual | B0 | Fast, direct |
| Multi-part | B1 or B2 | Handles multiple dimensions |
| Sequential dependencies | B2 | State passing helps reasoning |
| Comparison/Ablation | B2-NoState | Test without state passing |

## Key Differences Between Methods

### B0 vs B1
- **B0**: Single retrieval, single generation
- **B1**: Multiple retrievals (one per sub-question), parallel execution, combined answer

### B1 vs B2
- **B1**: Sub-questions answered independently (parallel)
- **B2**: Sub-questions answered sequentially, later questions see earlier answers

### B2 vs B2-NoState
- **B2**: State passing enabled (context from previous answers)
- **B2-NoState**: No state passing (each sub-question answered independently, but still sequential order)

## Configuration

Edit `config.yaml` to customize:

```yaml
llm:
  provider: openai  # or ollama
  generation_model: gpt-4  # or llama2
  decomposition_model: gpt-4
  temperature: 0.0

retrieval:
  top_k: 5
  section_boosting: true

chunking:
  chunk_size: 512
  chunk_overlap: 100
```

## Troubleshooting

### "Cannot connect to Ollama"
```bash
# Start Ollama server
ollama serve
```

### "OPENAI_API_KEY not found"
```bash
# Create .env file
echo "OPENAI_API_KEY=your-key-here" > .env
```

### "PDF processing failed"
- Ensure PDF contains extractable text
- Try a different PDF
- Check file is not corrupted

### Slow performance
- Use B0 for faster responses
- Use Ollama with smaller models
- Reduce `top_k` in config.yaml

## Testing the Frontend

### Test B0
```
Question: "What is the main contribution of this paper?"
Expected: Direct answer with citations
```

### Test B1
```
Question: "What are the contributions and what are the limitations?"
Expected: Sub-questions for each dimension, combined answer
```

### Test B2
```
Question: "What problem is addressed and how is it solved?"
Expected: Sequential execution trace showing reasoning steps
```

### Test B2-NoState
```
Question: "What are the key contributions and experimental results?"
Expected: Similar to B2 but without state passing between steps
```

## Next Steps

1. **Test with your PDFs**: Upload academic papers and try different methods
2. **Compare methods**: Use the same question with different methods to see differences
3. **Tune config**: Adjust `config.yaml` parameters for your use case
4. **Custom prompts**: Edit `src/generation/prompts.py` for custom behavior

## Support

- See `FRONTEND_USAGE.md` for detailed usage instructions
- See `HOW_IT_WORKS.md` for system architecture
- See `EVALUATION.md` for evaluation methodology

Enjoy the updated frontend! 🎉

