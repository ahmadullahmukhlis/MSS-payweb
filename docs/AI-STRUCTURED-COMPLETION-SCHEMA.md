# Schema-validated structured AI completions

Validate provider-neutral JSON completions against an explicit Pydantic schema. Reject duplicate keys and nonfinite constants. Model output remains untrusted even after structural validation; nested schema constraints require deliberate design.

Run `pytest tests/test_ai_structured_completion_schema.py`.
