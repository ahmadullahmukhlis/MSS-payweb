# Explicit AI completion provider failover

Pass CompletionFailover to the existing Agent or RAG service using explicitly approved providers. Retries selected transient completion errors only; embeddings stay with the first provider to preserve vector-space consistency. Failover may incur duplicate charges after timeouts and shares prompts with secondary providers. Configure consent, data residency, token budgets and timeouts before use.

Run `pytest tests/test_ai_completion_provider_failover.py`.
