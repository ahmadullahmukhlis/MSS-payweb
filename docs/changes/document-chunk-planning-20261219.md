# Add bounded document chunk plans and authorized ingestion

- `validate_document`
- `validate_chunk_settings`
- `chunk_spans`
- `document_prefix`
- `chunk_plan`
- `document_report`
- `require_embedding_budget`
- `ingest_checked`
- `ingest_authorized`
- `ingest_report`

Test: `python -m pytest -q tests/test_document_chunk_planning_20261219.py`. CI pending.

Existing ingestion replaces all chunks transactionally after embedding. Authorization must bind collection and document; concurrent writers need external coordination. Character chunking is not tokenization.
