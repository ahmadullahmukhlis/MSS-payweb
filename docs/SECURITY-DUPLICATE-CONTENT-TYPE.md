# Ambiguous request media type rejection

Reject duplicated or empty Content-Type fields before body decoding. This does not validate the selected media type or resolve ambiguity introduced by upstream proxies.

Run `pytest tests/test_security_duplicate_content_type.py`.
