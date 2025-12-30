# Evaluation Dataset and Process

This directory contains the evaluation infrastructure for the Executable Decomposition RAG MVP.

## Quick Start

### 1. Create Question Dataset

```bash
# Copy template and fill in your questions
cp questions_template.json questions.json

# Edit questions.json:
# - Replace paper_id with actual PDF filenames
# - Write gold answers for each question
# - Aim for 20 questions: 6 factual, 6 structured, 8 argumentative
```

**Important:** Focus on **argumentative questions** that require reasoning across sections. These are the primary test for B2 vs B1.

### 2. Run Evaluation

```bash
# From project root
python scripts/run_evaluation.py
```

This will:
- Index PDFs from `data/papers/`
- Run all 4 baselines (B0, B1, B2, B2-NoState) on each question
- Save results to `data/evaluation/results/evaluation_results_TIMESTAMP.json`

**Time estimate:** ~2-5 minutes per question (depending on LLM speed)

### 3. Manual Scoring

```bash
# Copy template
cp manual_scores_template.json results/manual_scores.json

# Open evaluation results JSON
# For each question, score all 4 baselines using rubric (docs/EVALUATION_RUBRIC.md)
# Fill in completeness (0-2), correctness, citation_coverage, compositionality_failure
```

**Scoring guide:** See [`docs/EVALUATION_RUBRIC.md`](../../docs/EVALUATION_RUBRIC.md)

**Key metrics:**
- **Completeness (0-2):** Does it fully address the question?
- **Correctness:** Correct / Partially Correct / Incorrect
- **Citation Coverage:** 0% / 50% / 100% (argumentative needs ≥2 sections)
- **Compositionality Failure:** Sub-questions answerable but final fails?

### 4. Compute Aggregated Metrics

```bash
# Generate final metrics table
python scripts/compute_metrics.py evaluation_results_TIMESTAMP.json
```

This will:
- Read evaluation results + manual scores
- Compute aggregated metrics
- Print results table (ready for report)
- Save aggregated metrics JSON

## File Structure

```
data/evaluation/
├── README.md                          # This file
├── questions_template.json            # Template for creating questions
├── questions.json                     # Your actual questions (create this)
├── manual_scores_template.json        # Template for manual scoring
└── results/
    ├── evaluation_results_TIMESTAMP.json    # System outputs
    ├── manual_scores.json                   # Your manual scores
    └── aggregated_metrics_*.json            # Final computed metrics
```

## Question Design Guidelines

### Factual Questions (6)

**Purpose:** Test basic retrieval and citation.

**Characteristics:**
- Answer is explicit in paper
- Typically single section
- All baselines should do reasonably well

**Examples:**
- "What dataset is used?"
- "What is the model architecture?"
- "What metrics are reported?"

### Structured Questions (6)

**Purpose:** Test multi-part decomposition and coverage.

**Characteristics:**
- Multiple dimensions required
- Answer spans 2-3 sections
- Decomposition should help

**Examples:**
- "What are the contributions and limitations?"
- "Compare proposed method to baselines"
- "What are the datasets, metrics, and results?"

### Argumentative Questions (8) ⭐ PRIMARY TEST

**Purpose:** Test distributed reasoning across sections (B2 vs B1).

**Characteristics:**
- Requires "why" reasoning
- Answer is implicit, distributed across sections
- Cannot be answered by concatenating section summaries
- Requires understanding connections between problem → solution

**Examples:**
- "Why do authors argue their approach is necessary?"
- "What is the motivation for [design choice]?"
- "Why is [technique] chosen over alternatives?"
- "What limitations does the approach acknowledge and why?"

**Critical:** These questions should require **sequential reasoning** where later sub-questions build on earlier ones. This is where B2 should significantly outperform B1.

## Expected Patterns

### B0 (Standard RAG)

- ✅ Strong on factual
- ⚠️ Weak on structured (misses parts)
- ❌ Fails on argumentative (says "Not stated")

### B1 (Parallel Decomposition)

- ✅ Strong on factual
- ✅ Strong on structured (good coverage)
- ❌ **Compositionality failures on argumentative** (sub-questions OK, final incomplete)

### B2 (Executable Decomposition)

- ✅ Strong on factual
- ✅ Strong on structured
- ✅ **Strong on argumentative** (sequential reasoning works)

### B2-NoState (Ablation)

- ✅ Strong on factual
- ✅ Strong on structured
- ⚠️ **Better than B1, worse than B2 on argumentative** (ordering helps but not enough)

## Evaluation Quality Checklist

Before finalizing your evaluation:

- [ ] 20 questions total (can be 15-25, but aim for 20)
- [ ] At least 8 argumentative questions
- [ ] All questions have gold answers
- [ ] Argumentative questions actually require cross-section reasoning
- [ ] Questions span different sections of papers
- [ ] No ambiguous or trick questions
- [ ] Scorer has read the rubric thoroughly
- [ ] Inter-rater check performed (5 sample questions by 2 scorers)
- [ ] Results show expected pattern (B2 > B2-NoState > B1 on argumentative)

## Troubleshooting

### "Paper PDF not found"

- Ensure PDFs are in `data/papers/`
- Name them `{paper_id}.pdf` to match question `paper_id` field
- Or use default `paper.pdf` for single-paper evaluation

### "LLM rate limits"

- Add delays between questions in `run_evaluation.py`
- Or run in batches: edit `questions.json` to subset

### "Compositionality failures not detected"

- Check sub_question_scores in manual scoring
- Failure = all sub-scores ≥1 BUT final completeness = 0
- Only applies to decomposed systems (B1, B2, B2-NoState)

### "Results seem wrong"

- Verify gold answers are correct
- Re-read paper sections for uncertain questions
- Check system outputs in evaluation_results JSON
- Ensure prompt templates not modified (frozen for evaluation)

## Citation

If using this evaluation framework:

```
Executable Decomposition RAG Evaluation
Version 1.0, 2025-01-30
Question types: Factual, Structured, Argumentative
Metrics: Completeness, Correctness, Compositionality Failure, Citation Coverage
```

---

**Next Steps:**

1. Create `questions.json` from template
2. Run `python scripts/run_evaluation.py`
3. Score outputs using `docs/EVALUATION_RUBRIC.md`
4. Run `python scripts/compute_metrics.py`
5. Include results table in report/thesis


