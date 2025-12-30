"""Prompt templates for citation-aware answer generation.

Version: 1.0 (Frozen for evaluation)
Date: 2025-01-30
DO NOT MODIFY during evaluation - any changes invalidate baseline comparisons.
"""

# Legacy prompt (kept for backwards compatibility)
CITATION_PROMPT = """You are an expert at answering questions about academic papers.

CRITICAL RULES:
1. Answer ONLY using information explicitly stated in the Context below
2. EVERY sentence must have a citation: [Page X, Section Y]  
3. If information is not in the Context, you MUST respond: "Not stated in provided evidence"
4. DO NOT use your general knowledge or make inferences

Context from the paper:
{context}

Question: {question}

Required format:
- Each claim followed by [Page X, Section Y]
- If Context doesn't contain the answer, respond exactly: "Not stated in provided evidence"

Answer:"""

# ============================================================================
# BASELINE B0: Standard RAG
# ============================================================================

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

PROVENANCE_AWARE_PROMPT = """You are answering questions about an academic paper. 
You must provide structured answers with provenance (claim → evidence → citation).

Context from the paper:
{context}

Question: {question}

For each dimension/sub-question, provide:
1. The claim or answer
2. The exact evidence quote from the paper
3. The citation: [Page X, Section Y, Chunk ID]

Format your answer as:
## [Dimension Name]
- **Claim**: [your claim]
- **Evidence**: "[exact quote from paper]"
- **Citation**: [Page X, Section Y]

If information is not found, state: "Not stated in paper" for that dimension.

Answer:"""

STRUCTURED_ANSWER_PROMPT = """Answer the following question about an academic paper using the provided context.

CRITICAL RULES:
1. Answer ONLY using information from the Context below
2. Every claim must have evidence and citation
3. If information is not in Context, state "Not stated in provided evidence"
4. DO NOT use general knowledge

Context:
{context}

Question: {question}

Provide a structured answer with the following format for each claim:
- Claim: [factual statement]
- Evidence: "[exact quote from paper]"
- Citation: [Page X, Section Y]

If the answer is not in the context, state "Not stated in provided evidence."

Answer:"""

# ============================================================================
# BASELINE B1: Parallel Decomposition (Per Sub-Question)
# ============================================================================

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

# ============================================================================
# BASELINE B2: Executable Decomposition (Sequential with State)
# ============================================================================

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

# ============================================================================
# BASELINE B2-NoState: Sequential Without State (Ablation)
# ============================================================================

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

# ============================================================================
# Special Prompts: Insufficiency Detection & Retry
# ============================================================================

INSUFFICIENCY_CHECK_PROMPT = """Evaluate if the following answer is sufficient.

Question: {sub_question}
Answer: {answer}

Is this answer sufficient? Consider:
- Does it directly address the question?
- Does it provide specific evidence?
- Or does it say "Not stated" / "insufficient"?

Respond ONLY with: "SUFFICIENT" or "INSUFFICIENT"

Evaluation:"""

RETRY_REPHRASE_PROMPT = """The following sub-question could not be answered with the initial evidence.

Original sub-question: {sub_question}
Initial answer: {initial_answer}

Rephrase this sub-question to search for alternative formulations or related concepts in the paper.

Rephrased sub-question:"""

# ============================================================================
# Grounding Constraints
# ============================================================================

MULTI_SECTION_CHECK = """
CRITICAL for argumentative questions:
- Your answer MUST cite at least TWO distinct sections
- If only one section is cited, the answer is incomplete
- Argumentative reasoning is typically distributed across Introduction, Methodology, and Discussion/Limitations
"""

# ============================================================================
# Stop Conditions (Per Dimension)
# ============================================================================

STOP_CONDITIONS = {
    "Contributions": "Contributions not explicitly stated in paper",
    "Problem and Motivation": "Motivation not explicitly stated in evidence",
    "Methodology": "Methodology details not provided in evidence",
    "Experimental Setup": "Experimental setup not described in evidence",
    "Results": "Results not stated in provided evidence",
    "Limitations": "Limitations not discussed in paper",
    "Future Work": "Future work not mentioned in paper",
    "Related Work": "Related work not discussed in evidence",
    "Abstract": "Abstract information not found",
    "General": "Not stated in paper"
}

