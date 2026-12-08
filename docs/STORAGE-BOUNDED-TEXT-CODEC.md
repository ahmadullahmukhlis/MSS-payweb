# Bounded UTF-8 text storage adapter

Use TextDisk for explicitly authorized UTF-8 documents on local Storage. Limits apply to encoded bytes, not characters. It preserves the previous object on rejected writes and does not render or sanitize text.

Run `pytest tests/test_storage_bounded_text_codec.py`.
