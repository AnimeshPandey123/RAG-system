"""Prompt templates for citation-aware answer generation."""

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

BASELINE_RAG_PROMPT = """Use the following pieces of context to answer the question. 
If you don't know the answer based on the context, say "Not found in the paper."

Context:
{context}

Question: {question}

Provide a detailed answer with citations. For each claim, cite the source using [Page X] format.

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

