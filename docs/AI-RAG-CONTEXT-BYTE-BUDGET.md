# Bounded RAG context construction

Use with a trusted authorized vector index to cap serialized reference bytes before completion. The budget is not a token limit or provider billing guarantee, and retrieval itself may allocate more memory.

Run `pytest tests/test_ai_rag_context_byte_budget.py`.
