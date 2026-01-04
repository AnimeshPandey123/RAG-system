# AI/ML Technical Documentation

This document provides explicit, detailed documentation of all AI/ML components, models, algorithms, techniques, and prompt engineering used in the RAG system.

## Table of Contents

1. [AI Models Used](#ai-models-used)
2. [RAG Algorithm Details](#rag-algorithm-details)
3. [Query Decomposition Techniques](#query-decomposition-techniques)
4. [State Passing and Compositional Reasoning](#state-passing-and-compositional-reasoning)
5. [Prompt Engineering](#prompt-engineering)
6. [Retrieval Algorithms](#retrieval-algorithms)
7. [Reranking Algorithms](#reranking-algorithms)
8. [Conflict Resolution AI](#conflict-resolution-ai)
9. [Answer Generation AI](#answer-generation-ai)
10. [Evaluation Metrics (AI-focused)](#evaluation-metrics-ai-focused)
11. [Model Parameters and Hyperparameters](#model-parameters-and-hyperparameters)
12. [AI Research Foundations](#ai-research-foundations)

---

## AI Models Used

### LLM Models

#### OpenAI Models

**Primary Models:**
- **GPT-4** (default)
  - **Context Window**: 8,192 tokens (input + output)
  - **Max Output Tokens**: Configurable, typically 1,000-2,000
  - **Temperature**: 0.0 (deterministic) for generation, 0.7 (configurable) for decomposition
  - **Capabilities**: Best quality for answer generation, query decomposition, and attribution checking
  - **Usage**: Primary model for all LLM tasks when using OpenAI provider
  - **Implementation**: [`src/utils/llm_factory.py`](src/utils/llm_factory.py) - `ChatOpenAI`

- **GPT-3.5-turbo** (fallback)
  - **Context Window**: 16,385 tokens
  - **Max Output Tokens**: 4,096
  - **Temperature**: 0.0 (default)
  - **Capabilities**: Faster and cheaper alternative, good for decomposition tasks
  - **Usage**: Fallback model or cost-effective option for decomposition
  - **When to Use**: When cost is a concern or GPT-4 is unavailable

**Model Selection Criteria:**
- **Generation**: GPT-4 recommended for best quality answers
- **Decomposition**: GPT-4 or GPT-3.5-turbo (GPT-3.5-turbo is sufficient and cheaper)
- **Attribution Checking**: GPT-4 recommended for accuracy

**Configuration Location**: [`config.yaml`](config.yaml)
```yaml
llm:
  generation_model: "gpt-4"        # Best quality
  decomposition_model: "gpt-4"      # Can use "gpt-3.5-turbo" for cost savings
  attribution_model: "gpt-4"        # Best accuracy
  temperature: 0.0                  # Deterministic (0.0) or creative (0.7+)
```

#### Ollama Models (Local LLMs)

**Supported Models:**
- **llama2** (7B, 13B, 70B variants)
  - **Context Window**: 4,096 tokens (7B/13B), 2,048 tokens (70B)
  - **Temperature**: 0.0 (default, configurable)
  - **Usage**: Local generation, decomposition, attribution
  - **Pull Command**: `ollama pull llama2`

- **mistral** (7B)
  - **Context Window**: 8,192 tokens
  - **Temperature**: 0.0 (default)
  - **Usage**: Fast local alternative to llama2
  - **Pull Command**: `ollama pull mistral`

- **llama3** (8B, 70B variants)
  - **Context Window**: 8,192 tokens (8B), varies for 70B
  - **Temperature**: 0.0 (default)
  - **Usage**: Latest Llama model, improved performance
  - **Pull Command**: `ollama pull llama3`

**Implementation**: [`src/utils/llm_factory.py`](src/utils/llm_factory.py) - `ChatOllama`
**Base URL**: `http://localhost:11434` (configurable in `config.yaml`)

### Embedding Models

#### OpenAI Embeddings

**text-embedding-3-small** (default)
- **Dimensions**: 1,536
- **Context Length**: 8,191 tokens
- **Performance**: Fast, cost-effective, good quality
- **Usage**: Default for most use cases
- **Implementation**: [`src/retrieval/vector_store.py`](src/retrieval/vector_store.py) - `OpenAIEmbeddings`

**text-embedding-3-large**
- **Dimensions**: 3,072
- **Context Length**: 8,191 tokens
- **Performance**: Higher quality, slower, more expensive
- **Usage**: When maximum retrieval quality is needed
- **Trade-off**: 2x dimensions = better quality but 2x storage/cost

**text-embedding-ada-002** (legacy)
- **Dimensions**: 1,536
- **Context Length**: 8,191 tokens
- **Performance**: Older model, still supported
- **Usage**: Backward compatibility

**Configuration**:
```yaml
embeddings:
  provider: "openai"
  model: "text-embedding-3-small"  # or "text-embedding-3-large", "text-embedding-ada-002"
```

#### Ollama Embeddings

**nomic-embed-text**
- **Dimensions**: 768
- **Context Length**: 8,192 tokens
- **Performance**: Good quality for local embeddings
- **Usage**: Local embedding generation without API costs
- **Pull Command**: `ollama pull nomic-embed-text`

**all-minilm**
- **Dimensions**: 384
- **Context Length**: 512 tokens
- **Performance**: Fast, smaller dimensions
- **Usage**: When speed is prioritized over quality

**Implementation**: [`src/retrieval/vector_store.py`](src/retrieval/vector_store.py) - `OllamaEmbeddings`

#### Sentence-Transformers (HuggingFace)

**all-MiniLM-L6-v2** (used for attribution checking)
- **Dimensions**: 384
- **Context Length**: 256 tokens
- **Performance**: Fast, local, no API key required
- **Usage**: Heuristic attribution checking, local similarity
- **Implementation**: [`src/evaluation/attribution_checker.py`](src/evaluation/attribution_checker.py)

**all-mpnet-base-v2**
- **Dimensions**: 768
- **Context Length**: 384 tokens
- **Performance**: Better quality than MiniLM, slower
- **Usage**: When better quality needed for local embeddings

**Configuration**:
```yaml
embeddings:
  provider: "sentence-transformers"
  model: "all-MiniLM-L6-v2"  # or "all-mpnet-base-v2"
```

### Reranking Models

#### Cross-Encoder Reranker

**Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- **Architecture**: BERT-based cross-encoder
- **Input Format**: Concatenated query + document text
- **Output**: Relevance score (0-1, higher = more relevant)
- **Dimensions**: 384 (hidden size)
- **Max Sequence Length**: 512 tokens
- **Scoring Mechanism**: Binary classification head on [CLS] token
- **Performance**: More accurate than bi-encoder (dense retrieval) as it sees query and document together
- **Implementation**: [`src/retrieval/reranker.py`](src/retrieval/reranker.py) - `CrossEncoderReranker`
- **Library**: `sentence-transformers`

**Mathematical Formulation**:
```
score = sigmoid(W · BERT([CLS] | query | [SEP] | document | [SEP]))
```
Where:
- `[CLS]` is the classification token
- `[SEP]` is the separator token
- `W` is the learned weight matrix
- `sigmoid` converts logits to probability

#### Cohere Reranker (Optional)

**Model**: `rerank-english-v3.0`
- **API-based**: Requires Cohere API key
- **Input Format**: Query + list of document texts
- **Output**: Relevance scores for each document
- **Performance**: High quality, adds external dependency
- **Implementation**: [`src/retrieval/reranker.py`](src/retrieval/reranker.py) - `CohereReranker`
- **Configuration**: Requires `COHERE_API_KEY` environment variable

---

## RAG Algorithm Details

### RAG Architecture

**Retrieval-Augmented Generation (RAG)** combines dense retrieval with LLM generation.

**Information Flow**:
1. **Query Input**: User question
2. **Query Embedding**: Convert query to vector using embedding model
3. **Retrieval**: Find top-k similar document chunks via vector similarity search
4. **Context Assembly**: Combine retrieved chunks into context
5. **Generation**: LLM generates answer conditioned on context
6. **Citation Extraction**: Extract citations from generated answer

**Mathematical Formulation** (RAG-Sequence variant):
```
P(answer | query) = Σ_d P(answer | query, d) · P(d | query)
```
Where:
- `d` is a retrieved document chunk
- `P(d | query)` is the retrieval probability (based on similarity)
- `P(answer | query, d)` is the generation probability

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator`

### Dense Retrieval Algorithm

**Algorithm Steps**:
1. **Embed Query**: Convert query text to embedding vector `q ∈ R^d`
   - Using same embedding model as documents
   - `d` = embedding dimensions (1536 for text-embedding-3-small)

2. **Compute Similarities**: For each document chunk `d_i` with embedding `e_i`:
   ```
   similarity(q, e_i) = cosine_similarity(q, e_i) = (q · e_i) / (||q|| · ||e_i||)
   ```
   - Dot product normalized by vector magnitudes
   - Range: [-1, 1], typically [0, 1] for normalized embeddings

3. **MIPS (Maximum Inner Product Search)**: 
   - ChromaDB uses approximate nearest neighbor search
   - Returns top-k documents with highest similarity scores
   - Default k=5 (configurable)

4. **Ranking**: Sort by similarity score (descending)

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `BaseRetriever`

**Time Complexity**: O(n) for exact search, O(log n) for approximate (ChromaDB uses HNSW index)

### Hybrid Retrieval Algorithm

**Combines Dense (semantic) + BM25 (keyword) retrieval**.

**Algorithm Steps**:

1. **Dense Retrieval**: Perform vector similarity search, get top-k documents with scores `s_dense`

2. **BM25 Retrieval**: Perform keyword-based retrieval
   - **BM25 Score Formula**:
   ```
   BM25(q, d) = Σ_{t ∈ q} IDF(t) · (f(t,d) · (k1 + 1)) / (f(t,d) + k1 · (1 - b + b · |d|/avgdl))
   ```
   Where:
   - `t` is a term in query `q`
   - `f(t,d)` is term frequency in document `d`
   - `IDF(t) = log((N - n(t) + 0.5) / (n(t) + 0.5))` (inverse document frequency)
   - `N` = total documents, `n(t)` = documents containing term `t`
   - `k1 = 1.2` (term frequency saturation parameter)
   - `b = 0.75` (length normalization parameter)
   - `|d|` = document length, `avgdl` = average document length

3. **Score Normalization**: Normalize both score sets to [0, 1] range
   ```
   s_dense_norm = (s_dense - min_dense) / (max_dense - min_dense)
   s_bm25_norm = (s_bm25 - min_bm25) / (max_bm25 - min_bm25)
   ```

4. **Weighted Combination**:
   ```
   s_hybrid = α · s_dense_norm + (1 - α) · s_bm25_norm
   ```
   Where `α = dense_weight` (default 0.5)

5. **Deduplication**: Remove duplicate documents by `chunk_id`

6. **Top-k Selection**: Return top-k documents by hybrid score

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `HybridRetriever`

**Benefits**: Captures both semantic similarity (dense) and exact keyword matches (BM25)

---

## Query Decomposition Techniques

### LLM-Based Decomposition

**Implementation**: [`src/decomposition/planner.py`](src/decomposition/planner.py) - `QueryPlanner._llm_decompose()`

**Algorithm Steps**:

1. **Prompt Construction**:
   - Include all available academic dimensions with descriptions
   - Include format instructions (Pydantic schema)
   - Include user query
   - Instructions for decomposition

2. **LLM Invocation**:
   - Model: `decomposition_model` from config (default: `gpt-4`)
   - Temperature: 0.0 (deterministic)
   - Output: Structured JSON matching Pydantic schema

3. **Structured Parsing**:
   - Parse JSON response using `PydanticOutputParser`
   - Schema: `QueryDecomposition` with `List[SubQuestion]`
   - Each `SubQuestion` contains:
     - `dimension`: Academic dimension label
     - `sub_question`: Decomposed question text
     - `expected_evidence_type`: Where to look
     - `stop_condition`: What to return if not found
     - `order`: Sequential order (1, 2, 3...)

4. **Section Mapping**: Add section hints based on dimension
   - Dimension → Preferred sections mapping
   - Example: Methodology → ["Method", "Methods", "Methodology"]

**Full Prompt Template** (from [`src/decomposition/planner.py`](src/decomposition/planner.py)):
```
You are an expert at decomposing academic paper questions into structured sub-questions.

Decompose the following question into sub-questions following the Self-Ask/Least-to-Most format.
Each sub-question should be tagged with an academic dimension and include expected evidence type and stop conditions.

Available dimensions:
- Contributions: Main contributions and novel aspects of the work
- Problem and Motivation: Problem statement, motivation, and research questions
- Methodology: Methods, algorithms, and approaches used
- Experimental Setup: Datasets, metrics, baselines, and experimental design
- Results: Experimental results, performance metrics, and findings
- Limitations: Limitations, weaknesses, and constraints of the work
- Future Work: Future directions and open questions
- Related Work: Related research and comparisons to prior work
- Abstract: Summary and overview from abstract
- General: General information not fitting other categories

Question: {query}

Instructions:
1. Break the question into ordered sub-problems (if multi-part)
2. For each sub-question, specify:
   - dimension: Which academic dimension it relates to
   - sub_question: The decomposed question
   - expected_evidence_type: Where to look (e.g., "limitations section", "abstract intro", "experiment table")
   - stop_condition: What to return if not found (e.g., "Not stated in paper")
   - order: Sequential order (1, 2, 3...) - later questions can reference earlier answers

If the question is single-part, return one sub-question.

{format_instructions}
```

### Self-Ask Format

**Original Paper**: Press et al. (2022) "Measuring and Narrowing the Compositionality Gap"

**Format Structure**:
- Explicit planner format with structured output
- Each sub-question tagged with metadata
- Ordered sequence for sequential reasoning

**Adaptation for Academic Papers**:
- Added academic dimension tags
- Added expected evidence types
- Added stop conditions per dimension
- Section mapping for retrieval

### Least-to-Most Prompting

**Original Paper**: Zhou et al. (2023) "Least-to-Most Prompting Enables Complex Reasoning"

**Two-Stage Approach**:
1. **Decomposition Stage**: Break complex question into simpler sub-questions
2. **Sequential Solving**: Answer sub-questions in order, using previous answers

**Implementation**: Used in B2 (Executable Decomposition) method

### Rule-Based Fallback

**Implementation**: [`src/decomposition/planner.py`](src/decomposition/planner.py) - `_rule_based_decompose()`

**Algorithm Steps**:

1. **Keyword Detection**: Check for split keywords
   - Keywords: `["and", "plus", "also", "compare", "both", "as well as"]`
   - If found → multi-part question

2. **Single Question Handling**:
   - If no split keywords → single question
   - Determine dimension using keyword matching
   - Return single sub-question

3. **Multi-Part Splitting**:
   - Split by "and" or "compare"/"vs"
   - For each part:
     - Determine dimension via keyword matching
     - Create sub-question with dimension tag
     - Assign order sequentially

**Keyword-to-Dimension Mapping**: [`src/decomposition/dimensions.py`](src/decomposition/dimensions.py) - `get_dimension_for_keyword()`

**Mapping Rules**:
- "contribution", "contribute", "novel" → Contributions
- "problem", "motivation" → Problem and Motivation
- "method", "methodology", "algorithm" → Methodology
- "experiment", "dataset", "baseline" → Experimental Setup
- "result", "performance" → Results
- "limitation", "weakness", "constraint" → Limitations
- "future" → Future Work
- "related", "background" → Related Work

---

## State Passing and Compositional Reasoning

### State Passing Mechanism

**Implementation**: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator._answer_with_state()`

**How Previous Answers Are Incorporated**:

1. **Execution State Building**:
   ```python
   execution_state = [
       {'sub_question': 'Q1', 'answer': 'A1'},
       {'sub_question': 'Q2', 'answer': 'A2'},
       ...
   ]
   ```

2. **Previous Context Formatting**:
   ```
   Previous sub-questions and answers:
   Sub-question 1: {Q1}
   Answer 1: {A1}
   
   Sub-question 2: {Q2}
   Answer 2: {A2}
   ```

3. **Prompt Integration**: Previous context + current context + current sub-question
   - LLM sees both previous answers and current retrieved documents
   - Can reference earlier answers when answering current question

**Token Management**:
- Previous context adds tokens to prompt
- Typical: ~100-500 tokens per previous answer
- Total context: Previous answers + Current documents + Prompt template
- Managed within LLM context window limits

### Compositional Reasoning

**How Later Sub-Questions Use Earlier Answers**:

**Example**:
- **Q1**: "What is the methodology?" → **A1**: "The paper uses transformer architecture..."
- **Q2**: "What are the limitations of this approach?" → Can reference A1: "The transformer architecture mentioned earlier has limitations..."

**Information Aggregation**:
- Answers accumulate across sub-questions
- Later questions build upon earlier reasoning
- Enables multi-step reasoning chains

**Reasoning Chain Construction**:
1. Answer Q1 using retrieved documents
2. Answer Q2 using: Q1's answer + Q2's retrieved documents
3. Answer Q3 using: Q1's answer + Q2's answer + Q3's retrieved documents
4. ... and so on

**Implementation**: B2 method uses this, B2-NoState does not (ablation)

### Execution Trace

**What Information Is Tracked**:

```python
execution_trace = [
    {
        'sub_question': 'Q1 text',
        'dimension': 'Methodology',
        'answer': 'A1 text',
        'sources': [Document objects],
        'order': 1
    },
    ...
]
```

**How Trace Is Used in Synthesis**:
- Final synthesis prompt includes full execution trace
- LLM sees complete reasoning chain
- Can construct coherent narrative following the chain

**Metadata Computation**:
- `num_steps`: Number of sub-questions
- `num_citations`: Total citations in final answer
- `num_distinct_sections`: Number of unique sections cited
- `sub_answers_sufficient`: Whether all sub-answers were sufficient
- `final_sufficient`: Whether final answer is sufficient
- `potential_compositionality_gap`: Flag if sub-answers sufficient but final not

**Implementation**: [`src/generation/executor.py`](src/generation/executor.py) - `_compute_metadata()`

---

## Prompt Engineering

### Prompt Templates

All prompt templates are defined in [`src/generation/prompts.py`](src/generation/prompts.py).

#### Citation Prompts

**BASELINE_RAG_PROMPT** (B0 method):
```
You are an expert at answering questions about academic papers.

CRITICAL RULES:
1. Answer ONLY using information from the Context below
2. Every factual claim must have a citation: [Page X, Section Y]
3. If the Context does not contain sufficient information, respond: "Not stated in paper"
4. DO NOT use external knowledge or make inferences beyond what is explicitly stated

Context from the paper:
{context}

Question: {question}

Provide a clear, concise answer with citations.

Answer:
```

**Variable Placeholders**:
- `{context}`: Retrieved document chunks, formatted as `[Page X, Section Y]\n{text}`
- `{question}`: User's question

**Format Instructions**: Citations must follow pattern `[Page X, Section Y]`

#### Decomposition Prompts

**Full Decomposition Prompt** (from [`src/decomposition/planner.py`](src/decomposition/planner.py)):
```
You are an expert at decomposing academic paper questions into structured sub-questions.

Decompose the following question into sub-questions following the Self-Ask/Least-to-Most format.
Each sub-question should be tagged with an academic dimension and include expected evidence type and stop conditions.

Available dimensions:
- Contributions: Main contributions and novel aspects of the work
- Problem and Motivation: Problem statement, motivation, and research questions
- Methodology: Methods, algorithms, and approaches used
- Experimental Setup: Datasets, metrics, baselines, and experimental design
- Results: Experimental results, performance metrics, and findings
- Limitations: Limitations, weaknesses, and constraints of the work
- Future Work: Future directions and open questions
- Related Work: Related research and comparisons to prior work
- Abstract: Summary and overview from abstract
- General: General information not fitting other categories

Question: {query}

Instructions:
1. Break the question into ordered sub-problems (if multi-part)
2. For each sub-question, specify:
   - dimension: Which academic dimension it relates to
   - sub_question: The decomposed question
   - expected_evidence_type: Where to look (e.g., "limitations section", "abstract intro", "experiment table")
   - stop_condition: What to return if not found (e.g., "Not stated in paper")
   - order: Sequential order (1, 2, 3...) - later questions can reference earlier answers

If the question is single-part, return one sub-question.

{format_instructions}
```

**Dimension Descriptions**: Explicit descriptions guide LLM to assign correct dimensions.

**Expected Evidence Types**: Examples help LLM understand where to look:
- "limitations section" → Look in Limitations/Discussion sections
- "abstract intro" → Look in Abstract/Introduction
- "experiment table" → Look in Results/Experiments sections

**Stop Conditions**: Per-dimension stop conditions:
- Contributions: "Contributions not explicitly stated in paper"
- Limitations: "Limitations not discussed in paper"
- etc.

#### Synthesis Prompts

**PARALLEL_SYNTHESIS_PROMPT** (B1 method):
```
Synthesize the following dimension-specific answers into ONE CONCISE final answer.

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

Synthesize into a concise answer:
```

**Redundancy Removal**: Explicit instruction to avoid repeating information across dimensions.

**Prioritization Rules**: Clear hierarchy for information importance.

**EXECUTABLE_SYNTHESIS_PROMPT** (B2 method):
```
Synthesize the execution trace into a final answer.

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

Final answer:
```

**Coherent Narrative**: Emphasis on following reasoning chain (not just combining answers).

**Logical Flow Preservation**: Maintains sequential reasoning structure.

#### Executable Step Prompts

**EXECUTABLE_STEP_PROMPT** (B2 with state):
```
You are answering sub-questions about an academic paper in sequence.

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

Answer:
```

**Previous Context Formatting**: Shows all previous Q&A pairs explicitly.

**State Integration**: Explicit instruction to use both previous answers and current context.

**SEQUENTIAL_NO_STATE_PROMPT** (B2-NoState):
```
Answer the following sub-question about an academic paper.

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

Answer:
```

**Key Difference**: No previous context, only current context.

#### Special Prompts

**INSUFFICIENCY_CHECK_PROMPT** (for retry logic):
```
Evaluate if the following answer is sufficient.

Question: {sub_question}
Answer: {answer}

Is this answer sufficient? Consider:
- Does it directly address the question?
- Does it provide specific evidence?
- Or does it say "Not stated" / "insufficient"?

Respond ONLY with: "SUFFICIENT" or "INSUFFICIENT"

Evaluation:
```

**RETRY_REPHRASE_PROMPT** (for retry logic):
```
The following sub-question could not be answered with the initial evidence.

Original sub-question: {sub_question}
Initial answer: {initial_answer}

Rephrase this sub-question to search for alternative formulations or related concepts in the paper.

Rephrased sub-question:
```

**MULTI_SECTION_CHECK** (for argumentative questions):
```
CRITICAL for argumentative questions:
- Your answer MUST cite at least TWO distinct sections
- If only one section is cited, the answer is incomplete
- Argumentative reasoning is typically distributed across Introduction, Methodology, and Discussion/Limitations
```

---

## Retrieval Algorithms

### Vector Similarity Search

**Cosine Similarity Computation**:

**Formula**:
```
cosine_similarity(q, d) = (q · d) / (||q|| · ||d||)
```

Where:
- `q` = query embedding vector
- `d` = document embedding vector
- `·` = dot product
- `||v||` = L2 norm (Euclidean length) of vector

**Normalized Embeddings**: OpenAI embeddings are L2-normalized, so:
```
cosine_similarity(q, d) = q · d  (when ||q|| = ||d|| = 1)
```

**Distance Metrics**: ChromaDB uses cosine similarity (equivalent to inner product for normalized vectors).

**Approximate Nearest Neighbor**: ChromaDB uses HNSW (Hierarchical Navigable Small World) index for fast approximate search.

**Time Complexity**:
- Exact search: O(n) where n = number of documents
- Approximate (HNSW): O(log n) average case

**Implementation**: [`src/retrieval/vector_store.py`](src/retrieval/vector_store.py) - `similarity_search()`

### BM25 Algorithm

**Full BM25 Formula**:
```
BM25(q, d) = Σ_{t ∈ q} IDF(t) · (f(t,d) · (k1 + 1)) / (f(t,d) + k1 · (1 - b + b · |d|/avgdl))
```

**Components**:

1. **Term Frequency (TF)**: `f(t,d)` = frequency of term `t` in document `d`

2. **Inverse Document Frequency (IDF)**:
   ```
   IDF(t) = log((N - n(t) + 0.5) / (n(t) + 0.5))
   ```
   Where:
   - `N` = total number of documents
   - `n(t)` = number of documents containing term `t`

3. **Term Frequency Saturation**: `(f(t,d) · (k1 + 1)) / (f(t,d) + k1 · ...)`
   - `k1 = 1.2` (default): Controls term frequency saturation
   - Prevents very frequent terms from dominating

4. **Length Normalization**: `(1 - b + b · |d|/avgdl)`
   - `b = 0.75` (default): Controls length normalization
   - `|d|` = document length (in words)
   - `avgdl` = average document length
   - Normalizes for document length bias

**Parameter Settings** (from LangChain BM25Retriever):
- `k1 = 1.2`: Term frequency saturation
- `b = 0.75`: Length normalization

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `HybridRetriever` uses `BM25Retriever` from LangChain

### Section-Aware Retrieval

**Metadata Filtering**:

**Algorithm**:
1. **Section Mapping**: Map expected evidence type to section names
   ```python
   section_map = {
       "limitations section": ["Limitations", "Discussion", "Future Work"],
       "methodology section": ["Methods", "Methodology", "Experimental Setup"],
       "results section": ["Results", "Experimental Results"],
       ...
   }
   ```

2. **Filtered Retrieval**: Retrieve with section filter
   ```python
   filter_dict = {"section": {"$in": sections}}
   docs = vector_store.similarity_search(query, k=k, filter=filter_dict)
   ```

3. **Fallback**: If filtered retrieval returns < k documents:
   - Perform unfiltered retrieval
   - Combine and deduplicate
   - Return top-k

**Section Boosting Algorithm**:
1. Retrieve more candidates (k * 3)
2. Separate into priority sections and others
3. Reorder: priority sections first, then others
4. Return top-k

**Implementation**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py) - `PerSubQuestionRetriever.retrieve_for_subquestion()`

---

## Reranking Algorithms

### Cross-Encoder Architecture

**Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2`

**Architecture Details**:
- **Base Model**: BERT-based (MiniLM variant)
- **Layers**: 6 transformer layers
- **Hidden Size**: 384 dimensions
- **Attention Heads**: 12
- **Parameters**: ~22M

**Input Format**:
```
[CLS] query_text [SEP] document_text [SEP]
```

**Tokenization**: BERT tokenizer (WordPiece), max 512 tokens

**Attention Mechanism**:
- Self-attention across query + document tokens
- Query tokens can attend to document tokens and vice versa
- More powerful than bi-encoder (which encodes separately)

**Scoring Function**:
```
score = sigmoid(W · h_[CLS])
```
Where:
- `h_[CLS]` = hidden state of [CLS] token (384-dim vector)
- `W` = learned weight matrix (384 → 1)
- `sigmoid` = converts to probability [0, 1]

### Reranking Process

**Algorithm Steps**:

1. **Pairwise Scoring**: For each query-document pair:
   ```python
   pair = [query, document_text]
   score = model.predict([pair])[0]
   ```

2. **Score Normalization**: Scores are already in [0, 1] range from sigmoid

3. **Sorting**: Sort documents by score (descending)

4. **Top-k Selection**: Return top-k documents

**Time Complexity**: O(n) where n = number of documents to rerank

**Batch Processing**: Can process multiple pairs in batch for efficiency

**Implementation**: [`src/retrieval/reranker.py`](src/retrieval/reranker.py) - `CrossEncoderReranker.rerank()`

**Advantages over Dense Retrieval**:
- Sees query and document together (cross-attention)
- More accurate relevance scoring
- Better for fine-grained ranking

**Trade-offs**:
- Slower: Must score each pair (can't pre-compute document embeddings)
- More expensive: Requires running model for each pair

---

## Conflict Resolution AI

### Contradiction Detection

**Current Implementation**: Simplified heuristic-based detection

**Algorithm** (from [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ConflictResolver._are_conflicting()`):

1. **Text Normalization**: Convert both documents to lowercase

2. **Negation Pattern Detection**:
   ```python
   negations = ["not", "however", "but", "although", "despite", "contrary"]
   has_negation = any(neg in text1 or neg in text2 for neg in negations)
   ```

3. **Topic Overlap Check**: (Simplified - currently returns False)
   - In practice: Would check semantic similarity
   - If similar topics but contradictory keywords → conflict

**Future Enhancement**: Could use LLM-based detection:
```
Prompt: "Do these two statements contradict each other?
Statement 1: {doc1_text}
Statement 2: {doc2_text}
Answer: Yes/No"
```

### Precedence Algorithm

**Section Hierarchy Scoring**:

**Precedence Values** (from [`config.yaml`](config.yaml)):
```yaml
precedence_hierarchy:
  Results: 4
  Experimental Results: 4
  Methodology: 3
  Methods: 3
  Discussion: 3
  Body: 2
  Abstract: 1
  Introduction: 1
  Related Work: 0
```

**Resolution Algorithm**:

1. **Detect Conflicts**: Identify contradictory document pairs

2. **Get Precedence**: For each document in conflict:
   ```python
   section = doc.metadata.get("section", "Body")
   precedence = SECTION_PRECEDENCE.get(section, 1)
   ```

3. **Select Preferred**:
   - If `prec1 > prec2`: Keep doc1, discard doc2
   - If `prec2 > prec1`: Keep doc2, discard doc1
   - If `prec1 == prec2`: Keep both with conflict note

4. **Generate Conflict Notes**:
   ```python
   note = f"The paper states [from {section1}, p{page1}] but also notes [from {section2}, p{page2}]."
   ```

**Deterministic**: Same conflicts always resolved the same way (no randomness)

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ConflictResolver.resolve_conflicts()`

---

## Answer Generation AI

### Citation Extraction

**Regex Pattern** (from [`src/generation/synthesizer.py`](src/generation/synthesizer.py)):
```python
citation_pattern = r'\[Page\s+(\d+)(?:,\s*Section\s+([^\]]+))?\]'
```

**Pattern Breakdown**:
- `\[Page\s+(\d+)\)`: Matches `[Page 5]` or `[Page 12]`
  - `\[` = literal `[`
  - `Page\s+` = "Page" followed by whitespace
  - `(\d+)` = capture group for page number
- `(?:,\s*Section\s+([^\]]+))?`: Optional section part
  - `(?:...)` = non-capturing group
  - `?` = optional (entire section part)
  - `,\s*Section\s+` = ", Section " with optional whitespace
  - `([^\]]+)` = capture group for section name (anything except `]`)

**Extraction Process**:
1. Find all matches using `re.finditer()`
2. For each match:
   - Extract page number (group 1)
   - Extract section name (group 2, if present)
   - Find corresponding source document
   - Create citation dict

**Fallback Strategy**: If no citations found in answer:
- Use top-3 source documents as citations
- Create citations from document metadata

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator._extract_citations()`

### Structured Parsing

**Claim-Evidence-Citation Extraction**:

**Format Pattern**:
```
- Claim: [factual statement]
- Evidence: "[exact quote from paper]"
- Citation: [Page X, Section Y]
```

**Parsing Algorithm** (from [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `_parse_structured_answer()`):

1. **Line-by-Line Parsing**:
   ```python
   for line in answer.split('\n'):
       if line.startswith("Claim:"):
           current_claim = line.replace("Claim:", "").strip()
       elif line.startswith("Evidence:"):
           current_evidence = line.replace("Evidence:", "").strip().strip('"')
       elif line.startswith("Citation:"):
           current_citation = line.replace("Citation:", "").strip()
   ```

2. **Structure Building**: Create dict for each claim-evidence-citation tuple

3. **Validation**: Ensure all three components present

### Synthesis Algorithms

**Redundancy Removal**:

**Process**:
1. Identify repeated facts across dimension answers
2. Keep only one instance (typically from highest-priority dimension)
3. Merge related claims into single statement

**Information Prioritization**:

**Priority Order** (from `PARALLEL_SYNTHESIS_PROMPT`):
1. Contributions (highest)
2. Methodology
3. Results
4. Others (lowest)

**Length Constraints**:
- Maximum 250 words (enforced in synthesis prompt)
- Keep 5-7 key claims (explicit instruction)

**Natural Language Generation**:
- Use natural prose (not bullet lists)
- Construct coherent sentences
- Maintain flow between claims

**Implementation**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ProvenanceAwareGenerator._combine_dimension_answers()`

---

## Evaluation Metrics (AI-focused)

### Attribution Checking

**LLM-Based Attribution Verification**:

**Prompt** (from [`src/evaluation/attribution_checker.py`](src/evaluation/attribution_checker.py)):
```
You are evaluating whether a cited evidence span actually supports a claim made in an academic paper answer.

Claim: {claim}

Cited Evidence: {evidence}

Does the evidence support the claim? Respond with one of:
- "supported": The evidence clearly and directly supports the claim
- "partially_supported": The evidence partially supports the claim but may be incomplete or require interpretation
- "unsupported": The evidence does not support the claim or contradicts it

Response (only one word: supported, partially_supported, or unsupported):
```

**Scoring**:
- `supported` → score = 1.0
- `partially_supported` → score = 0.5
- `unsupported` → score = 0.0

**Model**: `attribution_model` from config (default: `gpt-4`)

**Similarity-Based Checking** (heuristic alternative):

**Algorithm**:
1. Embed claim and evidence using sentence-transformers
2. Compute cosine similarity:
   ```
   similarity = (claim_embedding · evidence_embedding) / (||claim_embedding|| · ||evidence_embedding||)
   ```
3. Map to support level:
   - `similarity >= threshold` → supported
   - `similarity >= threshold * 0.7` → partially_supported
   - `similarity < threshold * 0.7` → unsupported

**Threshold**: `similarity_threshold = 0.7` (configurable)

**Model**: `all-MiniLM-L6-v2` (384 dimensions)

**Precision/Recall Computation**:

**Attribution Precision**:
```
precision = (claims with supported citations) / (total claims with citations)
```

**Attribution Recall**:
```
recall = (gold facts with correct citations) / (total gold facts)
```

### Hallucination Detection

**Unsupported Claim Identification**:

**Categories**:
1. **Unsupported-Cited**: Claim has citation but citation doesn't support it
2. **Unsupported-Uncited**: Claim has no citation and isn't in paper

**Detection Process**:
1. Extract all claims from answer
2. For each claim:
   - Check if it has citation
   - If cited: Verify citation supports claim (attribution check)
   - If uncited: Check if claim appears in retrieved documents

**Citation Validation**:
- Verify citation format is correct
- Verify cited page/section exists in paper
- Verify cited text actually appears at that location

**Breakdown Categories**:
- Supported-Cited: ✓
- Unsupported-Cited: ✗ (hallucination with false citation)
- Unsupported-Uncited: ✗ (hallucination without citation)

**Implementation**: [`src/evaluation/evaluator.py`](src/evaluation/evaluator.py)

---

## Model Parameters and Hyperparameters

### LLM Parameters

**Temperature**:
- **Default**: 0.0 (deterministic)
- **Configurable**: 0.0 - 2.0
- **Effect**: 
  - 0.0 = Most deterministic, consistent outputs
  - 0.7 = Some creativity (used in config.yaml for decomposition)
  - 1.0+ = More random, creative outputs
- **Usage**: 0.0 recommended for factual answers, 0.7 for decomposition

**Max Tokens**:
- **Default**: Model-dependent (GPT-4: 4,096 output tokens)
- **Not explicitly set**: Uses model default
- **Consideration**: Longer answers may be truncated

**Top-p / Top-k**: Not explicitly configured (uses model defaults)

**Stop Sequences**: Not configured (uses model defaults)

### Embedding Parameters

**Batch Size**: Not explicitly set (uses LangChain defaults, typically 100)

**Normalization**: 
- OpenAI embeddings: L2-normalized by default
- Sentence-transformers: Can be normalized (optional)

**Dimension Reduction**: Not used (full dimensions preserved)

### Retrieval Parameters

**Top-k Values**:
- **Default**: 5
- **Configurable**: `retrieval.top_k` in config.yaml
- **Trade-off**: Higher k = more context but more noise

**Similarity Thresholds**: Not used (returns top-k regardless of score)

**Hybrid Weights**:
- **Default**: `dense_weight = 0.5` (equal weight)
- **Configurable**: `retrieval.dense_weight` in config.yaml
- **Range**: 0.0 (BM25 only) to 1.0 (dense only)

### Chunking Parameters

**Token Limits**:
- **Chunk Size**: 512 tokens (default, configurable)
- **Chunk Overlap**: 100 tokens (default, configurable)
- **Encoding**: `cl100k_base` (OpenAI tokenizer)

**Overlap Strategies**:
- **Token-based**: Overlap measured in tokens (more accurate)
- **Character-based**: Fallback using character overlap

**Boundary Detection**:
- **Sentence Boundaries**: Attempts to respect sentence endings
- **Search Limit**: 50 tokens forward to find sentence end
- **Fallback**: Uses token boundary if no sentence end found

**Configuration**:
```yaml
chunking:
  chunk_size: 512      # Tokens
  chunk_overlap: 100   # Tokens
  encoding_name: "cl100k_base"
```

### Reranking Parameters

**Rerank Top-n**:
- **Default**: 20 (rerank top 20 from initial retrieval)
- **Configurable**: `reranking.rerank_top_n`

**Return Top-k**:
- **Default**: 5 (return top 5 after reranking)
- **Configurable**: `reranking.return_top_k`

**Trade-off**: Higher rerank_top_n = better quality but slower

---

## AI Research Foundations

### RAG (Lewis et al., 2020)

**Paper**: "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks" (NeurIPS 2020)

**Key Concepts**:
- **Probabilistic Model**: `P(answer | query) = Σ_d P(answer | query, d) · P(d | query)`
- **RAG-Sequence**: Generate entire answer from single retrieved document
- **RAG-Token**: Generate each token from different retrieved documents

**Implementation**:
- Uses RAG-Sequence variant (single retrieval pass)
- Retrieval: `P(d | query)` via dense similarity search
- Generation: `P(answer | query, d)` via LLM conditioned on retrieved context

**Reference**: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator`

### POSTTEXT (Tan et al., 2023)

**Paper**: "POSTTEXT: Planning, Organizing, and Searching over Text"

**Key Concepts**:
- **Query Analyzer & Planner (QAP)**: Decomposes queries into sub-questions
- **Provenance-aware Answer Generator (PAG)**: Generates answers with claim → evidence → citation mapping

**Implementation**:
- **QAP**: Implemented as `QueryPlanner` with dimension tagging
- **PAG**: Implemented as `ProvenanceAwareGenerator` with structured output format

**Reference**: 
- [`src/decomposition/planner.py`](src/decomposition/planner.py) - Query decomposition
- [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - Provenance-aware generation

### Least-to-Most (Zhou et al., 2023)

**Paper**: "Least-to-Most Prompting Enables Complex Reasoning in Large Language Models"

**Key Concepts**:
- **Two-Stage Prompting**: Decomposition → Sequential solving
- **Sub-problem Ordering**: Solve simpler sub-problems first
- **State Passing**: Later sub-problems can use earlier solutions

**Implementation**:
- **Decomposition Stage**: `QueryPlanner.decompose()` breaks query into ordered sub-questions
- **Sequential Solving**: `ExecutableDecompositionGenerator` answers sub-questions in order
- **State Passing**: Previous answers included in context for later questions

**Reference**: [`src/generation/executor.py`](src/generation/executor.py) - B2 method

### Self-Ask (Press et al., 2022)

**Paper**: "Measuring and Narrowing the Compositionality Gap in Language Models"

**Key Concepts**:
- **Explicit Planner Format**: Structured output with sub-questions
- **Sequential Reasoning**: Answer sub-questions in order
- **Compositional Reasoning**: Build complex answers from simpler parts

**Implementation**:
- **Format**: Pydantic schema for structured sub-question output
- **Sequential Execution**: Ordered sub-question answering
- **Adaptation**: Added academic dimension tags and section mapping

**Reference**: [`src/decomposition/planner.py`](src/decomposition/planner.py) - Decomposition format

---

## Code References

### Core AI Components

- **LLM Factory**: [`src/utils/llm_factory.py`](src/utils/llm_factory.py)
- **Query Decomposition**: [`src/decomposition/planner.py`](src/decomposition/planner.py)
- **Answer Generation**: 
  - Baseline: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `BaselineGenerator`
  - Provenance-aware: [`src/generation/synthesizer.py`](src/generation/synthesizer.py) - `ProvenanceAwareGenerator`
  - Executable: [`src/generation/executor.py`](src/generation/executor.py) - `ExecutableDecompositionGenerator`
- **Retrieval**: [`src/retrieval/retriever.py`](src/retrieval/retriever.py)
- **Reranking**: [`src/retrieval/reranker.py`](src/retrieval/reranker.py)
- **Vector Store**: [`src/retrieval/vector_store.py`](src/retrieval/vector_store.py)
- **Attribution Checking**: [`src/evaluation/attribution_checker.py`](src/evaluation/attribution_checker.py)
- **Prompts**: [`src/generation/prompts.py`](src/generation/prompts.py)

### Configuration

- **Config File**: [`config.yaml`](config.yaml)
- **Dimension Definitions**: [`src/decomposition/dimensions.py`](src/decomposition/dimensions.py)

---

## Examples

### Example 1: Query Decomposition (Real Data)

**Input Query**: "What are the motivation behind this?"

**Actual Decomposition Output** (from saved chat history):
```json
{
  "sub_questions": [
    "What is the problem being addressed by the paper, and why is it important or timely?",
    "What are the research questions, hypotheses, or objectives that the paper aims to answer as a result of the motivation?",
    "What prior work or gaps does the paper identify as motivating its study?",
    "What are the main contributions or novel aspects claimed to address the motivation?",
    "What future work, extensions, or open questions related to the motivation does the paper acknowledge?"
  ]
}
```

**Dimensions Assigned**:
- Sub-question 1: "Problem and Motivation"
- Sub-question 2: "Problem and Motivation"
- Sub-question 3: "Related Work"
- Sub-question 4: "Contributions"
- Sub-question 5: "Future Work"

**Source**: Real decomposition from chat history database

### Example 2: B1 Method - Sub-Question Details (Real Data)

**Question**: "What are the motivation behind this?"

**Sub-Question 1 Answer** (from saved data):
```
- Claim: The motivation is to address limitations of open-domain QA and knowledge-intensive generation by combining parametric memory (pre-trained generative models) with non-parametric memory (a retrieval index of passages) to generate accurate and plausible answers or questions, even when gold passages or Wikipedia-only knowledge are insufficient.

- Evidence: 
  - "MSMARCO as an open-domain abstractive QA task. ... some MSMARCO questions cannot be answered in a way that matches the reference answer without access to the gold passages. We also note that some MSMARCO questions cannot be answered using Wikipedia alone. Here, RAG can rely on parametric knowledge to generate reasonable responses." 
  - "We endow pre-trained, parametric-memory generation models with a non-parametric memory through a general-purpose fine-tuning approach which we refer to as retrieval-augmented generation (RAG). We build RAG models where the parametric memory is a pre-trained seq2seq transformer, and the non-parametric memory is a dense vector index of Wikipedia, accessed with a pre-trained neural retriever."

- Citation: [Page 5, Section Body]; [Page 2, Section Body]; [Page 5, Section Body]
```

**Sub-Question 3 Answer** (Related Work dimension):
```
- Claim: Not stated in paper
- Evidence: Not stated in paper
- Citation: Not stated in paper
```

**Final Synthesized Answer**:
```
The paper introduces a retrieval-augmented generation (RAG) framework that combines a pre-trained seq2seq parametric memory with a non-parametric memory—a dense Wikipedia index accessed via a pre-trained neural retriever—trained end-to-end through a general fine-tuning recipe (RAG) [Page 2, Section Body]. It formalizes two RAG formulations: one that conditions on the same retrieved passages across the entire generation and another that allows different passages per token, illustrating the flexibility of the approach [Page 1, Section Abstract]. Empirically, the authors report state-of-the-art results on three open-domain QA tasks, outperforming both parametric seq2seq models and task-specific retrieve-and-extract architectures [Page 1, Section Abstract].
```

**Source**: Real B1 method output from chat history database

### Example 3: B0 Method - Citation Extraction (Real Data)

**Question**: "what are the motivation behind this?"

**Generated Answer** (from saved data):
```
- The motivation is to bring hybrid parametric and non-parametric memory to the "workhorse of NLP," i.e., sequence-to-sequence models. [Page 2, Section 2]
- The approach endows pre-trained, parametric-memory generation models with a non-parametric memory through a general-purpose fine-tuning approach called retrieval-augmented generation (RAG). [Page 2, Section 2]
- RAG combines a retriever (providing latent documents) and a generator that conditions on those documents to produce output, enabling end-to-end training. [Page 2, Section 2]
- The motivation includes achieving the flexibility of closed-book approaches with the performance of open-book, retrieval-based approaches without expensive, specialized pre-training. [Page 2, Section 2]
- The retriever (initialized from DPR) uses retrieval supervision from Natural Questions and TriviaQA, shaping the latent documents used by the generator. [Page 2, Section 2]
- There are advantages to generating answers even when extraction is possible, because documents with clues can contribute toward a correct answer even if the answer is not verbatim in the source. [Page 2, Section 2]
- The broader impact notes that grounding in real factual knowledge (e.g., Wikipedia) makes generations less hallucinated and more controllable and interpretable. [Page 5, Section Broader Impact]
- RAG could be applied to domains like medicine to answer open-domain questions using a domain-specific index, improving usefulness in practical tasks. [Page 5, Section Broader Impact]
- The approach avoids the need for a separate re-ranker or extractive reader to achieve state-of-the-art performance. [Page 2, Section 2]
- The non-parametric memory can be updated or replaced to reflect changes in knowledge as the world evolves. [Page 2, Section 2]
```

**Extracted Citations** (via regex pattern):
- `[Page 2, Section 2]` - appears 6 times
- `[Page 5, Section Broader Impact]` - appears 2 times

**Source**: Real B0 method output from chat history database

### Example 4: Evaluation Dataset Questions (Real Data)

**From evaluation dataset** (`data/evaluation/questions.json`):

**Question L1** (Factual):
- **Query**: "What limitation of parametric language models motivates the use of retrieval augmentation?"
- **Type**: factual
- **Gold Answer**: "The authors argue that parametric language models store factual knowledge implicitly in their parameters, making it difficult to precisely access, manipulate, update, or verify this knowledge. As a result, their performance degrades on knowledge-intensive tasks that require accurate factual recall [Page 1, Introduction]."
- **Gold Citations**: `["[Page 1, Introduction]"]`

**Question L4** (Argumentative, requires sequential reasoning):
- **Query**: "Why do the authors argue that retrieval-augmented models are better suited than parametric-only models for knowledge-intensive tasks?"
- **Type**: argumentative
- **Requires Sequential Reasoning**: true
- **Gold Answer**: "The authors argue that retrieval-augmented models are better suited because they can explicitly access external knowledge sources at inference time, allowing them to retrieve precise and up-to-date information rather than relying on knowledge implicitly stored in model parameters. This improves factual accuracy, interpretability through provenance, and enables easier knowledge updates without retraining the entire model [Page 1, Introduction; Page 2, Motivation]."
- **Gold Citations**: `["[Page 1, Introduction]", "[Page 2, Motivation]"]`

**Source**: Evaluation dataset from `data/evaluation/questions.json`

### Example 5: State Passing (B2 Method - Real Data)

**Question**: "What are the motivation behind this?"

**Real Execution Trace** (from saved B2 method data):

**Sub-Question 1** (Order: 1):
- **Dimension**: "Problem and Motivation"
- **Sub-Question**: "What is the core problem or gap that the work aims to address, as stated in the introduction or problem statement?"
- **Answer**: 
  ```
  - Claim: Not stated in the provided excerpts.
  
  - Evidence: The included text covers the approach (RAG), experimental setup, and the tasks they evaluate on (open-domain QA, Jeopardy generation, fact verification), but does not include an explicit introduction or problem statement that clearly articulates the core gap or motivation. For example, sections shown focus on what RAG does and the experiments, rather than a formal statement of the gap in existing work.
  
  - Citation: Not available in the provided context (Introduction/Problem Statement text not included).
  ```

**Sub-Question 2** (Order: 2):
- **Dimension**: "Problem and Motivation"
- **Sub-Question**: "Why is this problem important or timely, according to the authors? What are the stated motivations for tackling it?"
- **Answer** (with state from Q1):
  ```
  - Claim: The authors motivate tackling this problem by arguing that grounding language models in real factual knowledge to reduce hallucinations and increase interpretability is important, enabling safer and more broadly applicable AI systems with direct societal benefits (including potential use in medical knowledge and helping people be more effective at their jobs).
  
  - Evidence: 
    - "the fact that it is more strongly grounded in real factual knowledge (in this case Wikipedia) makes it "hallucinate" less with generations that are more factual, and offers more control and interpretability."
    - "RAG could be employed in a wide variety of scenarios with direct benefit to society, for example by endowing it with a medical index and asking it open-domain questions on that topic, or by helping people be more effective at their jobs."
  
  - Citation: [Page 10, Broader Impact]
  ```

**Sub-Question 3** (Order: 3):
- **Dimension**: "Contributions"
- **Sub-Question**: "What are the main contributions or novel aspects claimed by the authors, and how do they address the motivated problem?"
- **Answer** (with state from Q1 and Q2):
  ```
  Claim: The authors' main contributions are the Retrieval-Augmented Generation (RAG) framework and its concrete instantiations, which fuse parametric and non-parametric memory to improve knowledge-intensive NLP tasks.
  
  - Evidence: "We explore a general-purpose fine-tuning recipe for retrieval-augmented generation (RAG) — models which combine pre-trained parametric and non-parametric memory for language generation."
  - Citation: [Page 1, Abstract]
  
  [... additional claims with citations ...]
  
  How these contributions address the motivated problem (grounding, hallucination, interpretability):
  - Evidence: "They cannot easily expand or revise their memory, can't straightforwardly provide insight into their predictions, and may produce "hallucinations"."
  - Evidence: "Hybrid models that combine parametric memory with non-parametric (i.e., retrieval-based) memories can address some of these issues because knowledge can be directly revised and expanded, and accessed knowledge can be inspected and interpreted."
  - Citation: [Page 1, Introduction]
  ```

**Note**: Sub-question 3's answer explicitly connects contributions to the motivated problem (hallucinations, interpretability) mentioned in earlier sub-questions, demonstrating state passing.

**Sub-Question 4** (Order: 4):
- **Dimension**: "Abstract"
- **Sub-Question**: "How is the motivation summarized in the abstract, and does it align with the motivation presented in the introduction?"
- **Answer** (with state from all previous questions):
  ```
  - Claim: The abstract motivates retrieval-augmented generation (RAG) as a general-purpose approach to ground language models in external knowledge by combining parametric and non-parametric memory, aiming to produce more factual language and yielding strong empirical results on knowledge-intensive tasks; this framing is intended to address knowledge grounding and reliability.
  
  - Evidence: [Multiple citations from Abstract and Introduction]
  
  - Alignment assessment: Yes. The abstract emphasizes grounding via a hybrid memory (parametric + non-parametric) and demonstrates outcomes (more factual, specific language; strong performance on knowledge-intensive tasks), which aligns with the introduction's stated motivations to reduce hallucinations, improve provenance, and enhance interpretability by enabling explicit, revisable, and inspectable knowledge sources.
  ```

**Execution Trace Structure** (from real data):
```json
[
  {
    "sub_question": "What is the core problem or gap that the work aims to address...?",
    "dimension": "Problem and Motivation",
    "answer": "- Claim: Not stated in the provided excerpts...",
    "order": 1,
    "sources": [/* 5 document chunks */]
  },
  {
    "sub_question": "Why is this problem important or timely...?",
    "dimension": "Problem and Motivation",
    "answer": "- Claim: The authors motivate tackling this problem...",
    "order": 2,
    "sources": [/* 5 document chunks */]
  },
  {
    "sub_question": "What are the main contributions...?",
    "dimension": "Contributions",
    "answer": "Claim: The authors' main contributions are...",
    "order": 3,
    "sources": [/* 5 document chunks */]
  },
  {
    "sub_question": "How is the motivation summarized in the abstract...?",
    "dimension": "Abstract",
    "answer": "- Claim: The abstract motivates retrieval-augmented generation...",
    "order": 4,
    "sources": [/* 5 document chunks */]
  }
]
```

**Source**: Real B2 method execution trace from chat history database

---

*End of AI/ML Technical Documentation*


