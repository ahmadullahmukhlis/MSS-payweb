# Add bounded strict JSON document and pointer operations

Ten implemented behaviors:

- Reject duplicate keys in strict JSON
- Load only object documents
- Load only array documents
- Escape pointer tokens
- Decode pointer tokens
- Resolve nested pointers
- Detect missing pointers
- Apply JSON merge patches without mutating input
- Enforce NDJSON record budget
- Measure encoded UTF-8 payload size

Run `python -m pytest -q tests/test_json_document_contracts_20261217.py`.
