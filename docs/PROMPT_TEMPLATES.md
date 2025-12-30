# Prompt Templates for Executable Decomposition RAG

**Purpose:** Freeze all prompt templates to ensure controlled, reproducible experiments across baselines.

**DO NOT MODIFY** these prompts during evaluation. Any changes invalidate baseline comparisons.

---

## 1. Baseline B0: Standard RAG Prompt

**File:** `src/generation/prompts.py`  
**Variable:** `BASELINE_RAG_PROMPT`

```python
BASELINE_RAG_PROMPT = """You are an expert at answering questions about academic papers.

CRITICAL RULES:
1. Answer ONLY using information from the Context below
2. Every factual claim must have a citation: [Page X, Section Y]
3. If the Context does not contain sufficient information, respond: "Not stated in paper"
4. DO NOT use external knowledge or make inferences beyond what is explicitly stated

Context from the paper:
{context}

Question: {question}

Provide a clear, concise answer with citations.

Answer:"""
```

**Usage:** Single-step retrieval → answer generation

---

## 2. Baseline B1: Parallel Decomposition (Per Sub-Question)

**File:** `src/generation/synthesizer.py`  
**Method:** `ProvenanceAwareGenerator._generate_multi_part`

### 2.1 Per-Dimension Prompt

```python
PARALLEL_SUBQUESTION_PROMPT = """Answer the following sub-question about an academic paper.

Context:
{context}

Sub-question: {sub_question}

Expected evidence location: {expected_evidence_type}

Instructions:
1. Answer ONLY using information from the Context
2. Provide structured answer:
   - Claim: [factual statement]
   - Evidence: "[exact quote from paper]"
   - Citation: [Page X, Section Y]

3. If not found, state: "{stop_condition}"

Answer:"""
```

**Key characteristic:** No access to other sub-question answers.

### 2.2 Final Synthesis Prompt (B1)

```python
PARALLEL_SYNTHESIS_PROMPT = """Synthesize the following dimension-specific answers into ONE CONCISE final answer.

CONSTRAINTS:
1. Maximum 250 words
2. Remove redundancy - state each fact once
3. Keep 5-7 key claims with citations [Page X, Section Y]
4. Use natural prose, not bullet lists
5. Skip dimensions that say "Not stated in paper"
6. Prioritize: Contributions > Methodology > Results > Others

Question: {question}

Dimension answers:
{dimension_answers}

Synthesize into a concise answer:"""
```

**Key characteristic:** Concatenation-based synthesis, no execution trace.

---

## 3. Baseline B2: Executable Decomposition (Sequential with State)

**File:** `src/generation/executor.py`  
**Class:** `ExecutableDecompositionGenerator`

### 3.1 Sequential Step Prompt (WITH Previous Context)

```python
EXECUTABLE_STEP_PROMPT = """You are answering sub-questions about an academic paper in sequence.

Previous sub-questions and answers:
{previous_context}

---

Current Context from paper:
{context}

Current sub-question: {sub_question}

Expected evidence location: {expected_evidence_type}

Instructions:
1. Use information from BOTH the previous answers AND the current context
2. Build upon earlier reasoning when relevant
3. Provide structured answer:
   - Claim: [factual statement]
   - Evidence: "[exact quote from paper]"
   - Citation: [Page X, Section Y]

4. If current context lacks information, check if previous answers help
5. If still insufficient, state: "{stop_condition}"

Answer:"""
```

**Key characteristic:** `{previous_context}` gives access to execution state.

**Previous context format:**
```
Sub-question 1: {text}
Answer 1: {answer}

Sub-question 2: {text}
Answer 2: {answer}

...
```

### 3.2 Final Synthesis Prompt (B2)

```python
EXECUTABLE_SYNTHESIS_PROMPT = """Synthesize the execution trace into a final answer.

Original question: {question}

Execution trace (sub-questions answered sequentially):
{execution_trace}

CONSTRAINTS:
1. Maximum 250 words
2. Construct a coherent narrative that follows the reasoning chain
3. Remove redundancy while preserving logical flow
4. Keep 5-7 key claims with citations [Page X, Section Y]
5. For argumentative questions, ensure at least TWO distinct sections are cited
6. If execution revealed "Not stated", acknowledge this honestly

Final answer:"""
```

**Key characteristic:** Synthesis sees the **execution trace** (ordered reasoning), not just parallel buckets.

---

## 4. Baseline B2-NoState: Sequential Without State (Ablation)

**File:** `src/generation/executor.py`  
**Class:** `ExecutableDecompositionGenerator` (with `use_state_passing=False`)

### 4.1 Sequential Step Prompt (NO Previous Context)

```python
SEQUENTIAL_NO_STATE_PROMPT = """Answer the following sub-question about an academic paper.

Context from paper:
{context}

Sub-question: {sub_question}

Expected evidence location: {expected_evidence_type}

Instructions:
1. Answer ONLY using information from the Context above
2. Provide structured answer:
   - Claim: [factual statement]
   - Evidence: "[exact quote from paper]"
   - Citation: [Page X, Section Y]

3. If not found, state: "{stop_condition}"

Answer:"""
```

**Key characteristic:** Identical to B1 per-step prompt, but executed **sequentially** (not in parallel).

### 4.2 Final Synthesis Prompt (B2-NoState)

Same as B2 (`EXECUTABLE_SYNTHESIS_PROMPT`), but with less context since steps were independent.

**Purpose:** Isolates whether **ordering alone** helps, or if **state passing** is necessary.

---

## 5. Special Prompt: Insufficiency Detection & Retry

**File:** `src/generation/executor.py`  
**Optional enhancement**

### 5.1 Insufficiency Check Prompt

```python
INSUFFICIENCY_CHECK_PROMPT = """Evaluate if the following answer is sufficient.

Question: {sub_question}
Answer: {answer}

Is this answer sufficient? Consider:
- Does it directly address the question?
- Does it provide specific evidence?
- Or does it say "Not stated" / "insufficient"?

Respond ONLY with: "SUFFICIENT" or "INSUFFICIENT"

Evaluation:"""
```

**Usage:** After generating sub-answer, check if retry is needed.

### 5.2 Retry Prompt (Rephrase)

```python
RETRY_REPHRASE_PROMPT = """The following sub-question could not be answered with the initial evidence.

Original sub-question: {sub_question}
Initial answer: {initial_answer}

Rephrase this sub-question to search for alternative formulations or related concepts in the paper.

Rephrased sub-question:"""
```

**Usage:** Generate alternative query for second retrieval attempt.

**Constraint:** Maximum **one retry** per sub-question to avoid infinite loops.

---

## 6. Grounding Constraint Prompts

### 6.1 Citation Enforcement

All prompts include:
```
Every factual claim must have a citation: [Page X, Section Y]
```

### 6.2 Multi-Section Requirement (Argumentative Questions)

For B2 final synthesis of argumentative questions:

```python
MULTI_SECTION_CHECK = """
CRITICAL for argumentative questions:
- Your answer MUST cite at least TWO distinct sections
- If only one section is cited, the answer is incomplete
- Argumentative reasoning is typically distributed across Introduction, Methodology, and Discussion/Limitations
"""
```

This is appended to `EXECUTABLE_SYNTHESIS_PROMPT` when `question_type == "argumentative"`.

---

## 7. Stop Conditions (Per Dimension)

These are passed as `{stop_condition}` in prompts:

| Dimension              | Stop Condition                                      |
| ---------------------- | --------------------------------------------------- |
| Contributions          | "Contributions not explicitly stated in paper"      |
| Methodology            | "Methodology details not provided in evidence"      |
| Results                | "Results not stated in provided evidence"           |
| Limitations            | "Limitations not discussed in paper"                |
| Future Work            | "Future work not mentioned in paper"                |
| Problem and Motivation | "Motivation not explicitly stated in evidence"      |
| General                | "Not stated in paper"                               |

**Purpose:** Ensures honest "I don't know" rather than hallucination.

---

## 8. Prompt Versioning and Reproducibility

**Version:** 1.0 (Frozen for evaluation)  
**Date:** 2025-01-30  
**LLM Configuration:**
- Model: GPT-4 (or as specified in `config.yaml`)
- Temperature: 0.0
- Max tokens: 500 (sub-answers), 800 (final synthesis)

**Change Policy:**
- Any modification to these prompts creates a new version
- All evaluations must note prompt version used
- Baseline comparisons are valid only within the same prompt version

---

## 9. Implementation Checklist

When implementing these prompts:

- [ ] All prompts use identical citation format: `[Page X, Section Y]`
- [ ] All prompts include grounding constraint ("answer ONLY using...")
- [ ] Stop conditions are consistently applied
- [ ] Previous context formatting is standardized
- [ ] Synthesis prompts have word limits
- [ ] Argumentative questions trigger multi-section check
- [ ] Temperature set to 0.0 for reproducibility
- [ ] All prompts logged with system outputs for debugging

---

## 10. Prompt Template Files

Store these in code as:

```python
# src/generation/prompts.py

BASELINE_RAG_PROMPT = """..."""
PARALLEL_SUBQUESTION_PROMPT = """..."""
PARALLEL_SYNTHESIS_PROMPT = """..."""
EXECUTABLE_STEP_PROMPT = """..."""
EXECUTABLE_SYNTHESIS_PROMPT = """..."""
SEQUENTIAL_NO_STATE_PROMPT = """..."""
INSUFFICIENCY_CHECK_PROMPT = """..."""
RETRY_REPHRASE_PROMPT = """..."""
MULTI_SECTION_CHECK = """..."""

# Stop conditions map
STOP_CONDITIONS = {
    "Contributions": "Contributions not explicitly stated in paper",
    "Methodology": "Methodology details not provided in evidence",
    # ... etc
}
```

---

**End of Prompt Templates**

*These prompts are designed to be directly copied into implementation. They are frozen for evaluation to ensure experimental control.*


