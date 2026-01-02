# Visual Method Comparison

## 🔄 How Each Method Works

### B0 - Standard RAG (Baseline)
```
┌─────────────────────────────────────────────┐
│         User Question                       │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│  Single Retrieval (Top 5 chunks)            │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│  Single Generation Pass                      │
│  (All context at once)                       │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│        Final Answer + Citations              │
└──────────────────────────────────────────────┘
```

**Characteristics:**
- ⚡ Fastest method
- 🎯 Best for simple, single-aspect questions
- 📝 Direct answer generation
- 🔍 Single retrieval pass

---

### B1 - Parallel Decomposition
```
┌─────────────────────────────────────────────┐
│         User Question                       │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│     Query Decomposition (LLM)                │
│  "What are contributions and limitations?"   │
└──────────────┬───────────────────────────────┘
               │
               ├──────────────┬──────────────┐
               ▼              ▼              ▼
    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
    │Sub-Q1:      │  │Sub-Q2:      │  │Sub-Q3:      │
    │Contributions│  │Limitations  │  │...          │
    └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
           │                │                │
           ▼                ▼                ▼
    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
    │ Retrieve    │  │ Retrieve    │  │ Retrieve    │
    │ (Top 5)     │  │ (Top 5)     │  │ (Top 5)     │
    └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
           │                │                │
           ▼                ▼                ▼
    ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
    │ Generate    │  │ Generate    │  │ Generate    │
    │ Answer 1    │  │ Answer 2    │  │ Answer 3    │
    └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
           │                │                │
           └────────────────┴────────────────┘
                           │
                           ▼
              ┌───────────────────────────┐
              │   Combine & Synthesize    │
              └───────────┬───────────────┘
                          │
                          ▼
              ┌───────────────────────────┐
              │  Final Answer + Citations │
              └───────────────────────────┘
```

**Characteristics:**
- 🔄 Parallel execution (sub-questions answered simultaneously)
- 🎯 Best for multi-part questions
- 📊 Shows dimension-specific answers
- ⚡ Medium speed (parallel processing)
- ❌ No state passing between sub-questions

---

### B2 - Executable Decomposition (WITH State)
```
┌─────────────────────────────────────────────┐
│         User Question                       │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│     Query Decomposition (LLM)                │
│  Order: 1→2→3 (Sequential dependency)       │
└──────────────┬───────────────────────────────┘
               │
               ▼
        ┌─────────────┐
        │ Step 1:     │
        │ Sub-Q1      │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Retrieve    │
        │ (Top 5)     │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Generate    │
        │ Answer 1    │
        └──────┬──────┘
               │
        [State: Answer 1] ──┐
               │             │
               ▼             │
        ┌─────────────┐      │
        │ Step 2:     │      │
        │ Sub-Q2      │◄─────┘ (Can see Answer 1!)
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Retrieve    │
        │ (Top 5)     │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Generate    │
        │ Answer 2    │
        │ (using A1)  │
        └──────┬──────┘
               │
        [State: Answer 1, 2] ──┐
               │                │
               ▼                │
        ┌─────────────┐         │
        │ Step 3:     │         │
        │ Sub-Q3      │◄────────┘ (Can see A1 & A2!)
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Retrieve    │
        │ (Top 5)     │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Generate    │
        │ Answer 3    │
        │ (using A1+2)│
        └──────┬──────┘
               │
               ▼
    ┌──────────────────────┐
    │ Final Synthesis      │
    │ (A1 + A2 + A3)       │
    └──────────┬───────────┘
               │
               ▼
    ┌──────────────────────┐
    │ Final Answer         │
    │ + Execution Trace    │
    │ + Metadata           │
    └──────────────────────┘
```

**Characteristics:**
- 🔗 Sequential execution with state passing
- 🎯 Best for complex, compositional questions
- 🧠 Later questions can build on earlier answers
- 📊 Shows complete execution trace
- ⚡ Slower (sequential processing)
- ✅ State passing enabled (key innovation!)

---

### B2-NoState - Sequential WITHOUT State
```
┌─────────────────────────────────────────────┐
│         User Question                       │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│     Query Decomposition (LLM)                │
│  Order: 1→2→3 (Sequential but independent)  │
└──────────────┬───────────────────────────────┘
               │
               ▼
        ┌─────────────┐
        │ Step 1:     │
        │ Sub-Q1      │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Retrieve    │
        │ (Top 5)     │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Generate    │
        │ Answer 1    │
        └──────┬──────┘
               │
        [No State Passing] ╳╳╳
               │
               ▼
        ┌─────────────┐
        │ Step 2:     │
        │ Sub-Q2      │  (Cannot see Answer 1)
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Retrieve    │
        │ (Top 5)     │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Generate    │
        │ Answer 2    │
        │ (independent)│
        └──────┬──────┘
               │
        [No State Passing] ╳╳╳
               │
               ▼
        ┌─────────────┐
        │ Step 3:     │
        │ Sub-Q3      │  (Cannot see A1 or A2)
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Retrieve    │
        │ (Top 5)     │
        └──────┬──────┘
               │
               ▼
        ┌─────────────┐
        │ Generate    │
        │ Answer 3    │
        │ (independent)│
        └──────┬──────┘
               │
               ▼
    ┌──────────────────────┐
    │ Final Synthesis      │
    │ (A1 + A2 + A3)       │
    └──────────┬───────────┘
               │
               ▼
    ┌──────────────────────┐
    │ Final Answer         │
    │ + Execution Trace    │
    │ + Metadata           │
    └──────────────────────┘
```

**Characteristics:**
- 🔗 Sequential execution WITHOUT state passing
- 🎯 Ablation baseline for comparison with B2
- ❌ Later questions CANNOT see earlier answers
- 📊 Shows execution trace (but no compositionality)
- ⚡ Slower (sequential processing)
- ❌ State passing disabled (for comparison)

---

## 🔍 Key Differences Summary

| Feature | B0 | B1 | B2 | B2-NoState |
|---------|----|----|----|-----------| 
| **Decomposition** | No | Yes | Yes | Yes |
| **Execution** | Single | Parallel | Sequential | Sequential |
| **State Passing** | N/A | No | **Yes** ✅ | No |
| **Sub-Questions** | 0 | Multiple | Multiple | Multiple |
| **Speed** | ⚡⚡⚡ | ⚡⚡ | ⚡ | ⚡ |
| **Compositionality** | No | Partial | **Full** ✅ | None |
| **Best For** | Simple | Multi-part | Complex | Ablation |

---

## 📊 Example Comparison

### Question: "What are the main contributions and what are the limitations?"

#### B0 Output:
```
→ Single retrieval
→ Direct answer: "The main contributions are... The limitations are..."
```

#### B1 Output:
```
→ Sub-Q1: "What are the main contributions?"
→ Sub-Q2: "What are the limitations?"
→ Parallel retrieval for both
→ Answer 1: "Contributions are..."
→ Answer 2: "Limitations are..."
→ Combined: "Regarding contributions... As for limitations..."
```

#### B2 Output:
```
→ Step 1: "What are the main contributions?"
  → Answer 1: "The paper contributes X, Y, Z..."
→ Step 2: "What are the limitations?" (sees Answer 1)
  → Answer 2: "Given the contributions mentioned (X,Y,Z), the limitations are..."
→ Final: Synthesized answer with compositionality
```

#### B2-NoState Output:
```
→ Step 1: "What are the main contributions?"
  → Answer 1: "The paper contributes X, Y, Z..."
→ Step 2: "What are the limitations?" (does NOT see Answer 1)
  → Answer 2: "The limitations are..." (independent)
→ Final: Synthesized answer without compositionality
```

---

## 🎯 When to Use Each Method

### Use B0 When:
- ✅ Simple factual questions
- ✅ Single-aspect queries
- ✅ Speed is critical
- ✅ Question is straightforward

**Example:** "What dataset was used?"

### Use B1 When:
- ✅ Multi-part questions
- ✅ Questions span multiple dimensions
- ✅ Want to see dimension-specific answers
- ✅ Parts are independent

**Example:** "What are the contributions and the results?"

### Use B2 When:
- ✅ Complex compositional questions
- ✅ Parts have dependencies
- ✅ Need reasoning across steps
- ✅ Quality > Speed

**Example:** "Given the methodology, what results were achieved and how do they relate to the claimed contributions?"

### Use B2-NoState When:
- ✅ Comparing with B2 (ablation study)
- ✅ Testing impact of state passing
- ✅ Evaluating compositionality gaps
- ✅ Research purposes

**Example:** Same as B2, but for comparison

---

## 🔬 Research Insight

The key innovation is **B2 vs B2-NoState comparison**:

```
B2 (with state) - B2-NoState (without state) = Impact of Compositionality

If B2 >> B2-NoState → Question benefits from state passing
If B2 ≈ B2-NoState → Question doesn't need compositionality
```

This helps identify **compositionality gaps** in RAG systems!

---

## 🎨 UI Features

Each method in the frontend shows:

### B0:
- ✅ Answer
- ✅ Citations
- ✅ Retrieved chunks

### B1:
- ✅ Answer
- ✅ Sub-questions by dimension
- ✅ Dimension-specific answers

### B2 & B2-NoState:
- ✅ Answer
- ✅ Execution plan (ordered sub-questions)
- ✅ Execution trace (step-by-step answers)
- ✅ Metadata (compositionality info, citations, etc.)

---

**Happy exploring the different methods!** 🚀

