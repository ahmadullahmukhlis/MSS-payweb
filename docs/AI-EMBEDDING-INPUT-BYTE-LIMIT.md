# Embedding input validation adapter

Wrap the existing provider interface to reject empty or oversized embedding inputs before network calls. UTF-8 byte counts are not token counts or billing estimates.

Run `pytest tests/test_ai_embedding_input_byte_limit.py`.
