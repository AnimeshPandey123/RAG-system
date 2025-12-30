# Evaluation Results

**System:** Executable Decomposition RAG  
**Evaluation Date:** [DATE]  
**Dataset:** 20 questions across [X] academic papers  
**Baselines:** B0 (Standard RAG), B1 (Parallel Decomposition), B2 (Executable Decomposition), B2-NoState (Ablation)

---

## Executive Summary

[**TO FILL:** 2-3 sentence summary of key findings]

Example:
> Executable decomposition (B2) achieves 85% improvement in completeness over parallel decomposition (B1) on argumentative questions, while maintaining equivalent performance on factual queries. The B2-NoState ablation confirms that state passing, not just ordering, is critical for complex reasoning tasks. Compositionality failure rate dropped from 37.5% (B1) to 12.5% (B2).

---

## Aggregated Results

### Overall Performance Across All Questions

| Metric                     | B0    | B1    | B2    | B2-NoState |
| -------------------------- | ----- | ----- | ----- | ---------- |
| Avg Completeness (0-2)     | X.XX  | X.XX  | X.XX  | X.XX       |
| Correctness (%)            | XX%   | XX%   | XX%   | XX%        |
| Compositionality Failure   | N/A   | XX%   | XX%   | XX%        |
| Citation Coverage (%)      | XX%   | XX%   | XX%   | XX%        |

**Total questions evaluated:** 20

[**TO FILL:** Replace X values with actual results from `compute_metrics.py`]

---

## Breakdown by Question Type

### Factual Questions (n=6)

| Baseline   | Avg Completeness | Notes                              |
| ---------- | ---------------- | ---------------------------------- |
| B0         | X.XX             | [TO FILL]                          |
| B1         | X.XX             | [TO FILL]                          |
| B2         | X.XX             | [TO FILL]                          |
| B2-NoState | X.XX             | [TO FILL]                          |

**Expected pattern:** All baselines should perform similarly (~1.8-2.0) as factual questions test basic retrieval.

**Actual observation:** [TO FILL - describe what you observed]

---

### Structured Questions (n=6)

| Baseline   | Avg Completeness | Notes                              |
| ---------- | ---------------- | ---------------------------------- |
| B0         | X.XX             | [TO FILL]                          |
| B1         | X.XX             | [TO FILL]                          |
| B2         | X.XX             | [TO FILL]                          |
| B2-NoState | X.XX             | [TO FILL]                          |

**Expected pattern:** Decomposed systems (B1, B2, B2-NoState) should outperform B0 (~0.5-1.0 improvement).

**Actual observation:** [TO FILL - describe what you observed]

---

### Argumentative Questions (n=8) ⭐ PRIMARY TEST

| Baseline   | Avg Completeness | Compositionality Failure Rate | Notes                              |
| ---------- | ---------------- | ----------------------------- | ---------------------------------- |
| B0         | X.XX             | N/A                           | [TO FILL]                          |
| B1         | X.XX             | XX%                           | [TO FILL]                          |
| B2         | X.XX             | XX%                           | [TO FILL]                          |
| B2-NoState | X.XX             | XX%                           | [TO FILL]                          |

**Expected pattern:** 
- B0 should score lowest (~0.0-0.5) - often says "Not stated"
- B1 should have high compositionality failure rate (30-50%) - sub-questions OK, final incomplete
- B2 should score highest (~1.5-2.0) - sequential reasoning succeeds
- B2-NoState should fall between B1 and B2 (~1.0-1.5)

**Actual observation:** [TO FILL - describe what you observed. This is the KEY RESULT.]

---

## Qualitative Examples

### Example 1: Compositionality Failure in B1, Success in B2

**Question:** [TO FILL - pick a representative argumentative question]

**Question Type:** Argumentative  
**Paper:** [paper_id]

#### B1 (Parallel Decomposition) - FAILURE

**Sub-question 1:** [TO FILL]
- **Answer:** [TO FILL - sub-answer 1]
- **Score:** 2 (Complete)

**Sub-question 2:** [TO FILL]
- **Answer:** [TO FILL - sub-answer 2]
- **Score:** 2 (Complete)

**Final Synthesized Answer:**
```
[TO FILL - copy actual B1 final answer]
```

**Score:** 0 (Incomplete)

**Analysis:** Despite both sub-questions being answered correctly, the final synthesis failed to connect them into a coherent "why" argument. This is a **compositionality failure**.

---

#### B2 (Executable Decomposition) - SUCCESS

**Sub-question 1:** [TO FILL]
- **Answer:** [TO FILL - sub-answer 1 with state]
- **Score:** 2 (Complete)

**Sub-question 2** (with access to previous answer):
- **Answer:** [TO FILL - sub-answer 2 building on 1]
- **Score:** 2 (Complete)

**Final Synthesized Answer:**
```
[TO FILL - copy actual B2 final answer]
```

**Score:** 2 (Complete)

**Analysis:** Sequential execution with state passing enabled sub-question 2 to build upon sub-question 1, resulting in a coherent argumentative answer citing [X] distinct sections.

---

### Example 2: [Optional - add 1-2 more examples]

[TO FILL - Optional: show another case where B2 clearly wins, or where B2-NoState falls short]

---

## Analysis and Interpretation

### Key Finding 1: Sequential Execution Reduces Compositionality Failures

[TO FILL - Discuss the compositionality failure rate difference between B1 and B2. Connect to Press et al.'s Self-Ask paper.]

Example:
> B1 exhibited compositionality failures in 37.5% of decomposed questions, primarily on argumentative types. In these cases, individual sub-questions were answered correctly (completeness ≥ 1), but the final synthesis failed to construct the distributed argument, resulting in "Not stated" or incomplete answers. B2 reduced this failure rate to 12.5% by enabling sequential execution with state passing, allowing later reasoning steps to build upon earlier ones.

### Key Finding 2: State Passing is Critical, Not Just Ordering

[TO FILL - Discuss the ablation result (B2-NoState vs B2). This validates that state passing is the key mechanism.]

Example:
> The B2-NoState ablation confirms that state passing, not mere sequential ordering, drives the improvement. B2-NoState scored X.XX on argumentative questions (vs B2's X.XX), showing that while ordering provides some benefit over parallel decomposition, explicit access to previous sub-answers is necessary for full argumentative reasoning.

### Key Finding 3: Grounding Maintained Across Baselines

[TO FILL - Discuss citation coverage. Show that B2 doesn't sacrifice grounding for completeness.]

Example:
> Citation coverage remained high across all decomposed systems (B1: XX%, B2: XX%, B2-NoState: XX%), demonstrating that executable decomposition maintains factual grounding while improving reasoning. Argumentative answers from B2 cited an average of X.X distinct sections, meeting the multi-section requirement.

---

## Limitations of This Evaluation

### Dataset Size

With 20 questions, statistical significance testing is limited. Results should be interpreted as demonstrative of the approach rather than definitive proof at scale.

### Manual Scoring

Completeness and correctness metrics require subjective judgment. We mitigated this through:
- Clear rubric definitions ([`docs/EVALUATION_RUBRIC.md`](docs/EVALUATION_RUBRIC.md))
- Gold answer references
- [Optional: Inter-rater reliability check on 5 sample questions showing X% agreement]

However, automated metrics would strengthen the evaluation in future work.

### Single Domain

Evaluation focuses on NLP/ML academic papers. Generalization to other academic domains (e.g., biology, physics, social sciences) is not tested.

### LLM Dependency

All baselines use the same LLM ([MODEL_NAME]). Performance characteristics may differ with other models, though the approach is model-agnostic.

### Limited Paper Coverage

Questions span [X] papers from our corpus. A larger, more diverse paper set would improve external validity.

---

## Conclusion

This evaluation validates our research claim:

> **Query decomposition alone is insufficient for complex academic QA. Sequential execution with state passing (Least-to-Most style) significantly improves answer completeness on argumentative questions while maintaining grounding.**

The results show:

1. **Clear improvement on target task:** B2 outperforms B1 by [X%] on argumentative questions
2. **Validated mechanism:** B2-NoState ablation confirms state passing is critical
3. **Maintained grounding:** Citation coverage remains high across all systems
4. **Identified failure mode:** Compositionality failures in parallel decomposition are measurable and addressable

These findings demonstrate that executable decomposition is a viable approach for academic RAG systems requiring distributed reasoning.

---

## Reproducibility

All evaluation artifacts are available in this repository:

- **Questions:** [`data/evaluation/questions.json`](data/evaluation/questions.json)
- **System outputs:** [`data/evaluation/results/evaluation_results_TIMESTAMP.json`](data/evaluation/results/)
- **Manual scores:** [`data/evaluation/results/manual_scores.json`](data/evaluation/results/)
- **Aggregated metrics:** [`data/evaluation/results/aggregated_metrics_*.json`](data/evaluation/results/)
- **Code:** [`scripts/run_evaluation.py`](scripts/run_evaluation.py), [`scripts/compute_metrics.py`](scripts/compute_metrics.py)
- **Methodology:** [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md)
- **Rubric:** [`docs/EVALUATION_RUBRIC.md`](docs/EVALUATION_RUBRIC.md)
- **Prompts:** [`docs/PROMPT_TEMPLATES.md`](docs/PROMPT_TEMPLATES.md)

To reproduce:

```bash
python scripts/run_evaluation.py
# Perform manual scoring
python scripts/compute_metrics.py evaluation_results_TIMESTAMP.json
```

---

## Future Work

1. **Scale evaluation:** Expand to 100+ questions across more papers and domains
2. **Automated metrics:** Develop automated completeness scoring (e.g., using LLM-as-judge with validation)
3. **Evidence typing:** Add evidence type classification (EXPERIMENT, ARGUMENT, LIMITATION) as proposed in literature review
4. **Views-lite engine:** Implement structured table extraction for aggregation queries
5. **Intent routing:** Add query intent classifier to select appropriate decomposition strategy
6. **Broader ablations:** Test retrieval k, chunking strategies, prompt variations

---

**END OF EVALUATION RESULTS**

*This document is designed to be included directly in a project report or thesis. Fill in bracketed sections with actual results.*


