# Add retrieval context budget planning and source inspection

Ten operations:
- `context_bytes`
- `question_bytes`
- `validate_question`
- `remaining_context`
- `fits_context`
- `select_references`
- `retrieve_references`
- `budget_report`
- `preview`
- `answer_bounded`

Run `python -m pytest -q tests/test_rag_budget_diagnostics_20261217.py`. CI pending.
Byte budgets cover serialized references, not total model tokens or provider overhead. Sources are untrusted.
