# Conventional Commit Messages

## Backend Changes

### 1. Implement B2 methods in backend service
```
feat(backend): implement B2 executable decomposition methods

- Add B2 (with state) and B2-NoState (no state) to rag_service
- Serialize execution_trace Document objects for JSON compatibility
- Add helper functions for sub-question conversion and retriever setup
- Return execution_trace in API response for both B2 variants

BREAKING CHANGE: None
```

### 2. Refactor backend to follow DRY principles
```
refactor(backend): extract common B2 logic into helper functions

- Extract _run_executable_decomposition() for B2/B2-NoState
- Extract _convert_sub_questions_to_dicts() for sub-question conversion
- Extract _create_query_planner() for QueryPlanner initialization
- Extract _create_per_subq_retriever() for retriever setup
- Reduce code duplication by ~100 lines

Improves maintainability and consistency across RAG methods.
```

### 3. Fix JSON serialization for execution_trace
```
fix(backend): serialize Document objects in execution_trace

- Add _convert_document_to_dict() helper function
- Add _serialize_execution_trace() to handle Document serialization
- Convert LangChain Document objects to dicts before JSON encoding
- Prevents "Object of type Document is not JSON serializable" error

Fixes issue when saving B2 execution traces to database.
```

## Frontend Changes

### 4. Add execution trace display to frontend
```
feat(frontend): display execution trace for B2 methods

- Add expandable execution trace section in MessageBubble
- Show sequential steps with sub-questions and answers
- Display step numbers, dimensions, and source counts
- Style with blue accent colors to distinguish from sub-questions

Enables users to see step-by-step reasoning for B2 methods.
```

### 5. Add B2 methods to method selection
```
feat(frontend): add B2 methods to chat creation dialog

- Include "B2 - Executable Decomposition (with state)" in method list
- Include "B2-NoState - Sequential (no state)" in method list
- Update NewChatDialog component with all 4 RAG methods

Completes Phase 2 method selection in React frontend.
```

## Combined Commit (if committing all together)

```
feat(backend,frontend): implement B2 executable decomposition

Backend:
- Add B2 and B2-NoState methods to rag_service
- Serialize execution_trace Document objects for JSON compatibility
- Refactor common logic into helper functions (DRY principle)
- Return execution_trace in API responses

Frontend:
- Add execution trace display in MessageBubble component
- Include B2 methods in chat creation dialog
- Support all 4 RAG methods (B0, B1, B2, B2-NoState)

Fixes JSON serialization error when saving B2 results to database.
```

