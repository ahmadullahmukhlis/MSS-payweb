# Add bounded evidence assembly and authorized RAG answers

- `validate_query`
- `validate_evidence`
- `prepare_evidence`
- `evidence_report`
- `no_evidence`
- `answer_messages`
- `validate_answer`
- `answer_evidence`
- `answer_authorized`
- `answer_report`

Test: `python -m pytest -q tests/test_rag_evidence_admission_20261219.py`. CI pending.

Source-level checks must supplement index-level isolation. Prompt instructions do not guarantee grounded or injection-resistant answers; the provider can still produce inaccurate responses.
