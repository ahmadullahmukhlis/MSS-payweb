# Add bounded RAG citation source validation and coverage reports

Ten operations:
- `source_index`
- `validate_answer`
- `citation_ids`
- `cited_sources`
- `uncited_ids`
- `citation_coverage`
- `require_citations`
- `require_answer_text`
- `citation_summary`
- `cited_answer_report`

Run `python -m pytest -q tests/test_citation_answer_contracts_20261217.py`. CI pending.
Citation membership and coverage do not prove factual support. Only supply already authorized sources.
