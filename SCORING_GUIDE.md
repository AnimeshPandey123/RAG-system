# Manual Scoring Guide

You've successfully run the evaluation! Now you need to manually score the results.

## 📊 Current Status

✅ **Evaluation Complete:** `evaluation_results_20251230_192806.json`  
✅ **4 questions** evaluated  
✅ **16 system responses** generated (4 questions × 4 baselines)

---

## 🎯 Scoring Options

### **Option 1: Streamlit Web Interface** ⭐ BEST OPTION

**Best for:** Everyone! Beautiful visual interface

```bash
streamlit run scripts/streamlit_scorer.py
```

**Open:** http://localhost:8501

**Features:**
- 🎨 Beautiful web UI in your browser
- 📊 Progress bar and navigation
- 🔄 Tab-based answer comparison
- 🎯 Radio buttons for scoring (no typing!)
- 💾 Auto-save and download JSON
- ✨ Expandable gold answers
- 📱 Works on any device

**Output:** `manual_scores_20251230_192806.json`

---

### **Option 2: Interactive CLI Scorer** (Recommended for first time)

**Best for:** Guided step-by-step scoring with prompts

```bash
python scripts/interactive_scorer.py evaluation_results_20251230_192806.json
```

**Features:**
- Shows each answer one at a time
- Displays gold answer for reference
- Prompts you for each score
- Auto-saves progress (Ctrl+C to exit anytime)
- Color-coded terminal output

**Output:** `manual_scores_20251230_192806.json`

---

### **Option 3: Markdown Sheet** (Alternative for batch scoring)

**Best for:** Quick review in your favorite editor

**Step 1: Generate sheet**
```bash
python scripts/generate_scoring_sheet.py evaluation_results_20251230_192806.json
```

**Step 2: Edit `scoring_sheet_20251230_192806.md`**

Open the markdown file and fill in the bracketed values:

```markdown
**SCORE:**
Completeness: [2]              ← Fill this in
Correctness: [Correct]         ← Fill this in
Citation Coverage: [100]       ← Fill this in
Notes: Answer is comprehensive
```

**Step 3: Convert to JSON**
```bash
# TODO: Create parser script
# For now, use Option 1 or manually create JSON
```

---

## 📝 Scoring Rubric

### **Completeness (0-2)**
- **0** = Incomplete or "Not stated in paper" when answer exists
- **1** = Partial - addresses 50-80% of question
- **2** = Complete - fully addresses question

### **Correctness**
- **Correct** = All claims accurate with proper citations
- **Partially Correct** = Mix of correct and incorrect claims
- **Incorrect** = Majority wrong or hallucinated

### **Citation Coverage (0/50/100)**
- **0** = No citations
- **50** = Has citations but <2 sections (for argumentative questions)
- **100** = Valid citations, ≥2 sections (for argumentative questions)

### **Compositionality Failure** (B1, B2, B2-NoState only)
- **true** = Sub-questions scored ≥1 each BUT final answer = 0
- **false** = Otherwise

This is the **KEY METRIC** to validate your hypothesis!

---

## 🔍 What to Look For

### **On Factual Questions (L1, T1):**
- All systems should perform similarly (~2.0 completeness)
- Basic retrieval is sufficient

### **On Argumentative Questions (L4, T4):** ⭐ KEY TEST
- **B0:** Might say "Not stated" (completeness = 0)
- **B1:** Watch for compositionality failures - sub-answers OK but final synthesis incomplete
- **B2:** Should show sequential reasoning, building arguments across sections
- **B2-NoState:** Should fall between B1 and B2

---

## 🚀 After Scoring

Once you have `manual_scores_*.json`:

```bash
python scripts/compute_metrics.py evaluation_results_20251230_192806.json
```

This will generate:
- `aggregated_metrics_*.json` - Summary tables
- Completeness scores by question type
- Compositionality failure rates
- Overall performance comparison

---

## 📈 Expected Results (Hypothesis)

If your system works as designed:

| Metric | B0 | B1 | B2 | B2-NoState |
|--------|----|----|----|-----------| 
| **Factual Q Completeness** | ~2.0 | ~2.0 | ~2.0 | ~2.0 |
| **Argumentative Completeness** | ~0.5 | ~1.0 | **~2.0** ✅ | ~1.5 |
| **Compositionality Failures** | N/A | 25-50% | **<10%** ✅ | <20% |

The key validation is: **B2 > B1 on argumentative questions**

---

## 💡 Recommended Workflow

1. **Use Streamlit Interface** (Option 1) ⭐
   - Open http://localhost:8501 in browser
   - Beautiful UI with tabs and radio buttons
   - Progress bar tracks completion
   - Takes ~10-15 minutes for 4 questions

2. **Review and save**
   - Click "💾 Save Scores" in sidebar
   - Or download JSON directly

3. **Run metrics computation**
   - See aggregated results
   - Validate your hypothesis

4. **For future runs:** Streamlit is still the best! But CLI (Option 2) or markdown (Option 3) work too

---

## 📂 File Structure

```
data/evaluation/results/
├── evaluation_results_20251230_192806.json    ← System outputs
├── scoring_sheet_20251230_192806.md           ← Markdown review sheet
├── manual_scores_20251230_192806.json         ← Your scores (to create)
└── aggregated_metrics_20251230_192806.json    ← Computed metrics
```

---

## ❓ Troubleshooting

**Q: Can I score questions out of order?**  
A: Yes, both tools support partial scoring. Ctrl+C in interactive mode saves progress.

**Q: What if I disagree with the gold answer?**  
A: Score based on the gold answer provided. Note disagreements in the "notes" field.

**Q: Can I edit scores after saving?**  
A: Yes, the JSON file is human-readable. Just edit and re-run compute_metrics.py.

**Q: Do I need to score all 4 baselines?**  
A: Yes, to get valid comparisons. But you can score question-by-question.

---

## 🎯 Quick Start

**Right now, open in your browser:**

👉 **http://localhost:8501** 👈

The Streamlit app is already running with your evaluation results loaded!

Or start it yourself:

```bash
cd /Users/animeshpandey/study/Artificial\ Inteligence/AI-Researcher
source .venv/bin/activate
streamlit run scripts/streamlit_scorer.py
```

Then navigate, review, and score! 🚀

---

**Need help?** Check `docs/EVALUATION_RUBRIC.md` for detailed scoring criteria.

