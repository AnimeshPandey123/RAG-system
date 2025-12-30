# Evaluation Rubric for Executable Decomposition RAG

**Purpose:** Provide clear, defensible criteria for manual scoring of system outputs.

**Use:** Two scorers should achieve ≥80% agreement using this rubric. In case of disagreement, consult gold answer and re-read paper section.

---

## Metric 1: Answer Completeness (0–2 scale)

**Definition:** Does the answer address all parts of the question with appropriate reasoning?

### Score: 0 (Incomplete)

**Criteria:**
- Answer says "Not stated in paper" when information actually exists
- Answer addresses <50% of question components
- Key reasoning steps are missing
- For multi-part questions, only one part is answered

**Examples:**

| Question                                                | Score 0 Answer                                           |
| ------------------------------------------------------- | -------------------------------------------------------- |
| "Why do authors argue RAG is necessary?"                | "Not stated in paper"                                    |
| "What are the contributions and limitations?"           | "The main contribution is X" (no limitations mentioned)  |
| "Compare method A and method B"                         | "Method A uses technique X" (B not discussed)            |

### Score: 1 (Partial)

**Criteria:**
- Answer addresses 50–80% of question components
- Some reasoning is provided but lacks depth
- For argumentative questions, provides facts but not the "why"
- For multi-part questions, addresses both parts but one is shallow

**Examples:**

| Question                                                | Score 1 Answer                                                           |
| ------------------------------------------------------- | ------------------------------------------------------------------------ |
| "Why do authors argue RAG is necessary?"                | "RAG retrieves external knowledge [Page 2]" (states what, not why)      |
| "What are the contributions and limitations?"           | "Contributions: X, Y. Limitations: not discussed in paper" (half answer)|
| "Compare method A and method B"                         | "A achieves 85% accuracy, B achieves 80%" (no explanation of difference)|

### Score: 2 (Complete)

**Criteria:**
- Answer addresses all components of the question
- Appropriate reasoning depth for question type
- For argumentative questions, provides both facts and reasoning
- For multi-part questions, all parts covered with balanced detail

**Examples:**

| Question                                                | Score 2 Answer                                                                                                                      |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| "Why do authors argue RAG is necessary?"                | "Authors argue RAG is necessary because static LLMs cannot access updated information [Page 2], leading to factual errors [Page 3]"|
| "What are the contributions and limitations?"           | "Contributions: novel X [Page 1], improved Y [Page 5]. Limitations: computationally expensive [Page 8]"                            |
| "Compare method A and method B"                         | "Method A achieves higher accuracy (85% vs 80%) but requires more compute [Page 6, Table 2]"                                       |

### Special Rules

**For factual questions:** Score 2 if correct fact + citation; score 0 if wrong or "not stated" when it exists.

**For argumentative questions:** Score 2 requires explaining the reasoning, not just stating facts.

---

## Metric 2: Answer Correctness (Categorical)

**Definition:** Are the factual claims in the answer accurate according to the paper?

### Score: Correct

**Criteria:**
- All factual claims are accurate
- All citations point to correct sections
- No hallucinated information
- Appropriate use of "Not stated" when information is genuinely absent

**Examples:**
- "The model uses BERT [Page 4, Methodology]" ← if paper actually says this
- "Limitations not discussed in paper" ← if paper truly has no limitations section

### Score: Partially Correct

**Criteria:**
- Mix of correct and incorrect claims
- Some claims lack citations when they should have them
- Citations are present but point to wrong sections
- Minor factual errors that don't change overall meaning

**Examples:**
- "The model uses BERT [Page 4]" ← correct, but also says "trained on 10 datasets" when paper says 5
- Correct claims but no citations provided
- Says information is "not stated" when it exists but is hard to find

### Score: Incorrect

**Criteria:**
- Majority of claims are factually wrong
- Hallucinated information presented as fact
- Citations point to sections that don't contain the claimed information
- Says "not stated" for information that is prominently stated

**Examples:**
- "The model achieves 95% accuracy [Page 6]" ← when paper reports 85%
- "Authors use GPT-4" ← when paper uses BERT (model confusion)
- Invents methodology details not in paper

### Edge Cases

**Case 1: "Not stated" for implicit information**
- If information requires inference across sections → Correct
- If information is stated explicitly but missed → Incorrect

**Case 2: Paraphrasing**
- Acceptable if meaning is preserved
- If paraphrase changes technical meaning → Partially Correct

**Case 3: Citation to general section vs. specific paragraph**
- `[Page 4, Methodology]` is acceptable if specific paragraph isn't critical
- For contentious claims, should cite specific location

---

## Metric 3: Citation Coverage (%)

**Definition:** Percentage of answers that include valid citations.

### Valid Citation Criteria

**Format:** Must follow `[Page X, Section Y]` or `[Page X]`

**Examples of valid citations:**
- `[Page 4, Methodology]`
- `[Page 2, Section 3.1]`
- `[Page 5]` (acceptable if section is ambiguous)

**Examples of invalid citations:**
- No citation present
- `[see paper]` (too vague)
- `[Introduction]` (no page number)

### Special Rule for Argumentative Questions

**Multi-Section Requirement:** Argumentative questions must cite **at least 2 distinct sections**.

**Distinct sections defined as:**
- Different section names (e.g., "Introduction" vs. "Methodology")
- OR same section name but pages ≥3 apart (e.g., Page 2 and Page 6)

**Scoring:**

| Citation Count        | Score |
| --------------------- | ----- |
| 0 citations           | 0%    |
| 1 citation            | 50%   |
| ≥2 distinct sections  | 100%  |

**Example:**

Answer: "Authors argue RAG is necessary because LLMs have outdated knowledge [Page 2, Introduction] and retrieval provides current information [Page 7, Discussion]"

→ **100%** (2 distinct sections)

Answer: "Authors argue RAG is necessary [Page 2, Introduction]"

→ **50%** (only 1 section for argumentative question)

---

## Metric 4: Compositionality Failure Rate

**Definition:** Cases where sub-questions are answerable but final answer fails.

### Detection Procedure

**Step 1:** For each decomposed question (B1, B2, B2-NoState):

1. Score each sub-question answer for completeness (0-2)
2. Score final synthesized answer for completeness (0-2)

**Step 2:** Identify failure:

```
If (all sub-question scores ≥ 1) AND (final answer score = 0):
    → Compositionality failure
```

### Example of Compositionality Failure

**Question:** "Why do authors argue RAG is necessary?"

**Decomposition:**
- Sub-Q1: "What problem do authors identify?" → Answer: "LLMs have outdated knowledge [Page 2]" (Score: 2)
- Sub-Q2: "How does RAG address this?" → Answer: "RAG retrieves current information [Page 7]" (Score: 2)

**Final Answer:** "Not stated in paper" (Score: 0)

→ **FAILURE DETECTED** (sub-questions answerable, final fails)

### Non-Failure Example

**Question:** "Why do authors argue RAG is necessary?"

**Decomposition:**
- Sub-Q1: "What problem do authors identify?" → Answer: "Not stated" (Score: 0)
- Sub-Q2: "How does RAG address this?" → Answer: "RAG retrieves information" (Score: 1)

**Final Answer:** "Problem not clearly stated, but RAG retrieves information [Page 7]" (Score: 1)

→ **NO FAILURE** (at least one sub-question incomplete)

### Calculation

```
Compositionality Failure Rate = (# failures) / (# total decomposed questions) × 100%
```

**Expected pattern:**
- B1 (parallel) should have **higher** failure rate
- B2 (executable) should have **lower** failure rate
- B2-NoState should fall between B1 and B2

---

## Scoring Workflow

### Step 1: Initial Review

1. Read question and gold answer
2. Read system output
3. Quick assessment: does it feel complete and correct?

### Step 2: Detailed Scoring

**Completeness:**
- Does it address all parts? (0/1/2)
- Check against examples in rubric

**Correctness:**
- Verify claims against paper
- Check citations point to right sections
- Mark: Correct / Partially Correct / Incorrect

**Citation Coverage:**
- Count citations
- For argumentative: check if ≥2 distinct sections
- Calculate: 0% / 50% / 100%

### Step 3: Record Scores

Use this template:

```json
{
  "question_id": "q1",
  "system": "B2",
  "completeness": 2,
  "correctness": "Correct",
  "citation_coverage": 100,
  "notes": "Excellent reasoning across sections"
}
```

### Step 4: Compositionality Check (for decomposed systems)

- If final score = 0 but sub-question scores ≥ 1, mark as failure
- Record which system had the failure

---

## Inter-Rater Reliability Check

**Before full evaluation:**

1. Two scorers independently score 5 random questions
2. Compare scores
3. Calculate agreement:
   - Completeness: must match exactly (0/1/2)
   - Correctness: must match category
   - Citation coverage: must match within 10%

4. If agreement < 80%, discuss disagreements and refine understanding
5. Proceed with full evaluation once aligned

---

## Scoring Tips

### Tip 1: Use Gold Answer as Anchor

Don't score in isolation. Always compare to gold answer:
- Does system answer cover same key points?
- Is reasoning depth similar?

### Tip 2: Be Strict on "Not Stated"

If system says "Not stated" but information exists (even if hard to find):
→ Completeness = 0, Correctness = Incorrect

### Tip 3: Separate Completeness from Correctness

- Complete but wrong → Completeness: 2, Correctness: Incorrect
- Incomplete but correct → Completeness: 0/1, Correctness: Correct

### Tip 4: Citation Coverage is Binary per Question

Don't average across claims within one answer. Either the answer has valid citations or it doesn't.

### Tip 5: When in Doubt, Consult Paper

If uncertain whether a claim is correct:
1. Find the cited section in paper
2. Read the context
3. Verify claim accuracy
4. If still uncertain, mark "Partially Correct" and note uncertainty

---

## Edge Case Resolutions

### Edge Case 1: Answer Exceeds Question Scope

**Situation:** Answer provides extra correct information beyond what was asked.

**Ruling:** 
- Completeness: Score 2 (addresses question fully)
- Correctness: If extra info is correct, still "Correct"
- Note: Extra detail is not penalized unless it dilutes the core answer

### Edge Case 2: Answer Uses Different Terminology

**Situation:** Paper says "transformer architecture", answer says "attention-based model"

**Ruling:**
- If semantically equivalent → Correct
- If meaning is narrower/broader → Partially Correct
- If different concept → Incorrect

### Edge Case 3: "Not Stated" is Genuinely Correct

**Situation:** Question asks about future work, paper has no future work section.

**Ruling:**
- Completeness: Score 2 (correctly identified absence)
- Correctness: Correct
- Citation Coverage: N/A (can't cite what doesn't exist)

### Edge Case 4: Partial Decomposition Failure

**Situation:** In B1, one sub-question fails but others succeed. Final answer is partial.

**Ruling:**
- NOT a compositionality failure (sub-question incompleteness explains final incompleteness)
- Just score final answer normally

### Edge Case 5: Citation Format Variations

**Acceptable variations:**
- `[Page 4, Section 3]` ← standard
- `[P. 4, Methods]` ← acceptable
- `[4, Methodology]` ← acceptable

**Unacceptable:**
- `(Page 4)` ← wrong format
- `[See Methodology]` ← no page number

**Ruling:** Accept minor format variations if page + section are identifiable.

---

## Summary Checklist for Each Question

For each system output, verify:

- [ ] Completeness scored (0/1/2) with justification
- [ ] Correctness scored (Correct / Partially / Incorrect)
- [ ] Citation coverage calculated (0% / 50% / 100%)
- [ ] If argumentative: verified ≥2 sections cited
- [ ] If decomposed system: checked for compositionality failure
- [ ] Notes added for any edge cases or uncertainties
- [ ] Compared to gold answer

---

## Output Format

Final scores should be aggregated into table:

| Metric                   | B0    | B1    | B2    | B2-NoState |
| ------------------------ | ----- | ----- | ----- | ---------- |
| Avg Completeness (0-2)   | X.XX  | X.XX  | X.XX  | X.XX       |
| Correctness (%)          | XX%   | XX%   | XX%   | XX%        |
| Compositionality Failure | N/A   | XX%   | XX%   | XX%        |
| Citation Coverage (%)    | XX%   | XX%   | XX%   | XX%        |

Plus per-question breakdown in JSON:

```json
{
  "questions": [
    {
      "question_id": "q1",
      "question_type": "argumentative",
      "baselines": {
        "B0": {"completeness": 0, "correctness": "Incorrect", "citation_coverage": 0},
        "B1": {"completeness": 1, "correctness": "Partially Correct", "citation_coverage": 50},
        "B2": {"completeness": 2, "correctness": "Correct", "citation_coverage": 100},
        "B2-NoState": {"completeness": 1, "correctness": "Correct", "citation_coverage": 100}
      }
    }
  ]
}
```

---

**End of Evaluation Rubric**

*This rubric is designed to enable consistent, defensible manual scoring for 20 questions. Scorers should reference this document throughout evaluation.*

