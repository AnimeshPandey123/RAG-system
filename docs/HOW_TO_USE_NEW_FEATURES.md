# How to Use New Features - Step by Step Guide

## 🎉 Welcome!

This guide walks you through using the two new features:
1. 📜 **Conversation History**
2. 🔄 **All Methods Comparison**

---

## 🚀 Getting Started

### Start the Application
```bash
streamlit run demo.py
```

Your browser will open automatically at `http://localhost:8501`

---

## 📜 Feature 1: Conversation History

### What You'll See

**Sidebar (right side):**
```
📜 History
├── 0 question(s) in history  (initially)
└── "No history yet"
```

**Main Area (after first question):**
```
📜 Conversation History
└── View X Previous Question(s) ▼
```

### Step-by-Step Usage

#### 1. Ask Your First Question

1. Select a method (e.g., "B0 - Standard RAG")
2. Upload your PDF
3. Enter a question: "What is the main contribution?"
4. Click "Generate Answer"
5. Wait for the answer

**Result:** ✅ Question + answer automatically saved!

#### 2. Check the History

**In Sidebar:**
- Counter updates: "1 question(s) in history"

**In Main Area:**
- New section appears: "📜 Conversation History"
- Click "View 1 Previous Question(s)" to expand

**You'll see:**
```
Question 1
├── Q: What is the main contribution?
├── Method: B0 - Standard RAG
├── A: The main contribution is... [answer preview]
└── Asked at: 2026-01-01 12:34:56
```

#### 3. Ask More Questions

Repeat steps 1-2 with different questions:
- "What datasets were used?"
- "What are the limitations?"
- etc.

Each answer is automatically added to history!

#### 4. Review History

Click the expander to see all previous Q&A pairs:
- Most recent at the top
- Older ones below
- Scroll through them
- Answers show preview (first 300 chars)

#### 5. Clear History (When Done)

**When to clear:**
- Switching to a different paper
- Starting a new research topic
- History getting too long

**How to clear:**
1. Go to Sidebar
2. Find "📜 History" section
3. Click "🗑️ Clear History" button
4. Confirm (history is deleted)

**Result:** ✅ History is empty, counter resets to 0

---

## 🔄 Feature 2: All Methods Comparison

### What It Does

Runs all 4 RAG methods on the same question and shows results side-by-side for comparison.

**Methods compared:**
- B0 - Standard RAG
- B1 - Parallel Decomposition
- B2 - Executable Decomposition (with state)
- B2-NoState - Sequential (no state)

### Step-by-Step Usage

#### 1. Select "All Methods"

**In Sidebar:**
1. Find "RAG Method" section
2. Click radio button: **"All Methods (Compare)"**

#### 2. Upload PDF

Same as before - click "Choose a PDF file" and select your paper

#### 3. Enter Your Question

Important questions work best:
- "What are the main contributions and what are the limitations?"
- "What problem is addressed and how is it solved?"
- "What methodology is used and what results were achieved?"

#### 4. Click "Generate Answer"

**What happens:**
```
🔄 Comparing All Methods
Running all 4 methods for comparison...

Running B0 - Standard RAG...
✅ B0 completed

Running B1 - Parallel Decomposition...
✅ B1 completed

Running B2 - Executable Decomposition (with state)...
✅ B2 completed

Running B2-NoState - Sequential (no state)...
✅ B2-NoState completed

✅ All Methods Completed!
```

**Time:** Expect 2-4 minutes depending on question complexity

#### 5. View Results in Tabs

Five tabs appear:

##### Tab 1: B0
```
B0 - Standard RAG
├── Answer (direct response)
└── Citations (expandable)
```

##### Tab 2: B1
```
B1 - Parallel Decomposition
├── Answer (synthesized)
└── Sub-Questions (expandable)
    ├── 1. [Contributions] What are the contributions?
    └── 2. [Limitations] What are the limitations?
```

##### Tab 3: B2
```
B2 - Executable Decomposition (with state)
├── Answer (sequential with state)
└── Execution Trace (expandable)
    ├── Step 1: Answer to sub-Q1
    └── Step 2: Answer to sub-Q2 (sees step 1)
```

##### Tab 4: B2-NoState
```
B2-NoState - Sequential (no state)
├── Answer (sequential without state)
└── Execution Trace (expandable)
    ├── Step 1: Answer to sub-Q1
    └── Step 2: Answer to sub-Q2 (independent)
```

##### Tab 5: Summary
```
📈 Summary Comparison

Comparison Table:
┌────────────┬───────────────┬───────────┬─────────┐
│ Method     │ Answer Length │ Citations │ Status  │
├────────────┼───────────────┼───────────┼─────────┤
│ B0         │ 234          │ 5         │ ✅      │
│ B1         │ 412          │ 7         │ ✅      │
│ B2         │ 487          │ 8         │ ✅      │
│ B2-NoState │ 398          │ 6         │ ✅      │
└────────────┴───────────────┴───────────┴─────────┘

Answer Previews:
├── B0 Answer Preview ▼
├── B1 Answer Preview ▼
├── B2 Answer Preview ▼
└── B2-NoState Answer Preview ▼
```

#### 6. Analyze Results

**Questions to ask yourself:**
- Which method gave the most detailed answer?
- Which method has most citations?
- Are B2 and B2-NoState different? (compositionality gap)
- Which method best answered your question?

**Example analysis:**
```
Looking at the summary:
- B2 has longest answer (487 chars) ✅
- B2 has most citations (8) ✅
- B2 answer is more coherent than B2-NoState
- Conclusion: B2 is best for this question type

Action: Use B2 for similar questions in future
```

#### 7. Review in History

The comparison is automatically saved to history:
- Check history to see the comparison again
- All 4 answers stored
- Can review anytime during session

---

## 🎯 Real-World Workflows

### Workflow 1: Exploring a New Paper

```
Goal: Understand a paper thoroughly

Steps:
1. Upload paper
2. Ask overview question with "All Methods"
   Q: "What are the main contributions and methodology?"
   → Compare results, pick best method (e.g., B2)

3. Use picked method for remaining questions:
   - "What datasets were used?" (B2)
   - "What are the results?" (B2)
   - "What are the limitations?" (B2)

4. Review history to see all answers

5. Copy/export important information

6. Clear history before next paper
```

### Workflow 2: Method Evaluation (Research)

```
Goal: Evaluate which method works best for your use case

Steps:
1. Prepare 5-10 representative questions
2. For each question:
   - Select "All Methods"
   - Run comparison
   - Note which method performs best

3. Analyze patterns:
   - B0 best for: simple factual questions
   - B1 best for: multi-part independent questions
   - B2 best for: complex compositional questions

4. Document findings

5. Use optimal method for production
```

### Workflow 3: Quick Research Session

```
Goal: Answer multiple questions quickly

Steps:
1. Upload paper
2. Ask first question (B0 - fastest)
3. Check history to see answer
4. Ask second question (B0)
5. Check history to compare both answers
6. Continue with more questions
7. Review all answers in history at end
8. Clear history when done
```

---

## 💡 Pro Tips

### History Tips

1. **Review before asking**
   - Check history first to avoid duplicate questions
   - See if answer is already there

2. **Use for comparison**
   - Ask related questions
   - Compare answers in history
   - Spot patterns or contradictions

3. **Clear regularly**
   - Clear when switching papers
   - Prevents confusion
   - Keeps UI clean

4. **Copy important answers**
   - History is session-based (temporary)
   - Copy important answers before closing
   - Or take screenshots

### Comparison Tips

1. **Use for important questions**
   - Don't use "All Methods" for every question
   - Reserve for key research questions
   - Saves time and API costs

2. **Check Summary first**
   - Start with Summary tab
   - See which methods succeeded
   - Identify best performing method
   - Then read individual tabs

3. **Look for compositionality**
   - Compare B2 vs B2-NoState tabs
   - If B2 much better → compositionality matters
   - If similar → compositionality doesn't matter

4. **Use findings**
   - Note which method works best
   - Use that method for similar questions
   - Document in your research notes

### Combined Usage

1. **Comparison + History**
   - Run comparison for first question
   - Pick best method from comparison
   - Use that method for remaining questions
   - Review all in history at end

2. **Iterative refinement**
   - Ask question
   - Review answer in history
   - Refine question
   - Ask again
   - Compare in history

---

## ❓ FAQ

### History

**Q: Where is history stored?**
A: In browser session memory (temporary)

**Q: Is history saved if I close browser?**
A: No, history is lost. Copy important answers first.

**Q: Can I export history?**
A: Not yet (potential future feature). Use copy/paste for now.

**Q: How many questions can I store?**
A: No hard limit, but recommended to clear after 20-30 questions

**Q: Can I delete individual history items?**
A: Not yet, only "Clear All". Future feature.

### Comparison

**Q: How long does "All Methods" take?**
A: 1-4 minutes depending on question complexity

**Q: Does it cost 4x more API calls?**
A: Yes, if using OpenAI. Use Ollama for free local testing.

**Q: What if one method fails?**
A: Others still complete. Failed method shows error in its tab.

**Q: Can I pick which methods to compare?**
A: Not yet (potential future feature). Currently all 4 run.

**Q: Can I run methods in parallel?**
A: Not yet (currently sequential). Future enhancement.

---

## 🐛 Troubleshooting

### History Not Showing

**Problem:** Asked question but history is empty

**Solutions:**
1. Check if answer completed successfully
2. Refresh page (but note: this clears history)
3. Try asking another question

### Comparison Taking Too Long

**Problem:** "All Methods" stuck or very slow

**Solutions:**
1. Check LLM provider connection (OpenAI/Ollama)
2. Try simpler question first
3. Use individual method instead
4. Check terminal for error messages

### History Shows Wrong Info

**Problem:** History displays incorrect method or answer

**Solutions:**
1. This shouldn't happen - it's a bug
2. Clear history and try again
3. Report issue if persists

---

## 📚 Next Steps

1. **Try it yourself**
   ```bash
   streamlit run demo.py
   ```

2. **Experiment with both features**
   - Ask a few questions, build history
   - Try "All Methods" comparison
   - Review history to see all Q&A

3. **Find your workflow**
   - What works best for your use case?
   - When to use history?
   - When to use comparison?

4. **Read more documentation**
   - `NEW_FEATURES.md` - Detailed feature docs
   - `QUICK_REFERENCE.md` - Quick reference card
   - `FRONTEND_USAGE.md` - Complete usage guide

---

## ✅ Checklist

Before you start:
- [ ] Streamlit installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] LLM provider configured (OpenAI or Ollama)
- [ ] PDF ready for testing

Your first session:
- [ ] Start application (`streamlit run demo.py`)
- [ ] Upload PDF
- [ ] Ask first question (any method)
- [ ] Check history appears
- [ ] Ask second question
- [ ] Review history with 2 entries
- [ ] Try "All Methods" comparison
- [ ] Review results in tabs
- [ ] Check Summary tab
- [ ] Clear history
- [ ] Verify history is empty

---

## 🎉 You're Ready!

You now know how to use:
- ✅ Conversation History
- ✅ All Methods Comparison

**Start exploring!** 🚀

```bash
streamlit run demo.py
```

---

**Questions?** Check the other documentation files!

**Having fun?** Great! Enjoy the enhanced RAG system! 🎉

