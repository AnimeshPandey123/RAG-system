# Quick Reference Card

## 🚀 Start the Frontend
```bash
streamlit run demo.py
```

## 📋 5 Options Available

| Method | Description | When to Use |
|--------|-------------|-------------|
| **All Methods** | Run all 4 methods & compare | Evaluation, research, finding best method |
| **B0** | Standard RAG | Simple questions, fastest |
| **B1** | Parallel Decomposition | Multi-part questions |
| **B2** | Sequential + State | Complex compositional questions |
| **B2-NoState** | Sequential, No State | Ablation/comparison |

## 📜 New Features

### Conversation History
- ✅ Automatically saves all Q&A pairs
- ✅ View history above question input
- ✅ Clear history anytime (sidebar button)
- ✅ Shows timestamps and methods used

### All Methods Comparison
- ✅ Run all 4 methods at once
- ✅ Compare results side-by-side in tabs
- ✅ See summary statistics
- ✅ Perfect for evaluation and research

## 🎯 Quick Examples

### All Methods - Comparison
```
Method: All Methods (Compare)
Question: What are the contributions and limitations?
Expected: All 4 methods run, comparison tabs shown
Time: ~2-4 minutes
Use: Finding best method for your question type
```

### B0 - Simple Question
```
Question: What dataset was used in this paper?
Expected: Direct answer with citations
Time: ~5-10 seconds
```

### B1 - Multi-Part
```
Question: What are the contributions and the limitations?
Expected: Sub-questions → Dimension answers → Combined
Time: ~15-20 seconds
```

### B2 - Compositional
```
Question: What problem is addressed, what solution is proposed, and what results were achieved?
Expected: Sequential execution with state passing
Time: ~20-30 seconds
```

### B2-NoState - Ablation
```
Question: Same as B2
Expected: Sequential but no state passing
Time: ~20-30 seconds
Purpose: Compare with B2 to measure compositionality impact
```

## 🔧 Configuration

### Use OpenAI
```bash
# Create .env file
echo "OPENAI_API_KEY=sk-..." > .env
```

### Use Ollama (Free, Local)
```bash
# Install Ollama
brew install ollama  # macOS
# or visit: https://ollama.ai

# Start Ollama
ollama serve

# Pull a model
ollama pull llama2
```

## 📊 Method Selector

```
Simple question?           → Use B0
Multi-part question?       → Use B1
Complex/compositional?     → Use B2
Need ablation comparison?  → Use B2-NoState
```

## 🎨 UI Structure

```
Sidebar:
  ├── RAG Method (Radio: All, B0, B1, B2, B2-NoState) [NEW!]
  ├── LLM Provider (OpenAI/Ollama)
  ├── Advanced Options (Hybrid, Reranking)
  └── 📜 History [NEW!]
      ├── Question count
      └── 🗑️ Clear History button

Main Area:
  ├── 📜 Conversation History (expandable) [NEW!]
  │   └── Previous Q&A with timestamps
  ├── Upload PDF
  ├── Enter Question
  ├── Generate Answer (Button)
  └── Results:
      ├── Single Method Results:
      │   ├── Answer
      │   ├── Sub-questions / Execution Plan (expandable)
      │   ├── Execution Trace (B2 only, expandable)
      │   ├── Citations (expandable)
      │   └── Metadata (expandable)
      └── All Methods Results (tabs): [NEW!]
          ├── B0 Tab
          ├── B1 Tab
          ├── B2 Tab
          ├── B2-NoState Tab
          └── Summary Tab (comparison)
```

## 📁 Key Files

| File | Purpose |
|------|---------|
| `demo.py` | Main Streamlit app |
| `config.yaml` | Configuration |
| `FRONTEND_USAGE.md` | Detailed usage guide |
| `FRONTEND_CHANGES.md` | Quick start guide |
| `UPDATE_SUMMARY.md` | Complete summary |
| `METHOD_COMPARISON_VISUAL.md` | Visual method comparison |
| `test_methods.py` | Programmatic testing |

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| Can't connect to Ollama | Run `ollama serve` |
| No OpenAI API key | Create `.env` with `OPENAI_API_KEY=...` |
| PDF processing fails | Ensure PDF has extractable text |
| Slow responses | Use B0 or smaller models |
| Empty answers | Rephrase question or try different method |

## 📚 Sample PDFs

Test with papers in `data/papers/`:
- `lewis2020.pdf`
- `tan2023.pdf`

## ⚡ Performance Tips

1. **Use B0** for simple questions (fastest)
2. **Cache PDFs** - keep same PDF uploaded for multiple questions
3. **Use Ollama** for development (no API costs)
4. **Reduce top_k** in `config.yaml` for faster retrieval
5. **Use smaller models** (llama2 vs llama2:70b)

## 🔬 Research Use

For evaluating compositionality gaps:
```
1. Run same question with B2
2. Run same question with B2-NoState
3. Compare results
4. Delta = Impact of state passing
```

## 📖 Documentation

- **Quick Start**: This file
- **Usage Guide**: `FRONTEND_USAGE.md`
- **Changes**: `FRONTEND_CHANGES.md`
- **Summary**: `UPDATE_SUMMARY.md`
- **Visual Guide**: `METHOD_COMPARISON_VISUAL.md`

## 🎓 Example Questions by Type

### Factual (B0)
- "What dataset was used?"
- "What is the accuracy reported?"
- "Who are the authors?"

### Multi-Part (B1)
- "What are the contributions and limitations?"
- "What methodology was used and what were the results?"

### Compositional (B2)
- "Given the methodology, what results were achieved and how do they compare to baselines?"
- "What problem is addressed, what solution is proposed, and what evidence supports its effectiveness?"

### Ablation (B2-NoState)
- Use same questions as B2 for comparison

## 💡 Tips

- **Hover over (?)** in UI for tooltips
- **Expand sections** to see details
- **Try different methods** for same question
- **Check execution trace** in B2 to see reasoning
- **View metadata** to see compositionality info
- **Use history** to review previous answers [NEW!]
- **Compare all methods** for important questions [NEW!]
- **Clear history** when switching papers [NEW!]

## 🎉 What's New

### Latest Updates (Jan 2026)
1. **📜 Conversation History**: Auto-saves all Q&A pairs
2. **🔄 All Methods Comparison**: Run all 4 methods at once
3. **📊 Comparison Summary**: See statistics and previews
4. **🗑️ Clear History**: One-click history reset

---

**Need more details?** 
- New Features: `NEW_FEATURES.md` [NEW!]
- Full Usage Guide: `FRONTEND_USAGE.md`
- Visual Comparison: `METHOD_COMPARISON_VISUAL.md`

**Ready to start?** Run: `streamlit run demo.py` 🚀

