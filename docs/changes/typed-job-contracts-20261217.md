# Add typed job preparation and transactional group dispatch

Ten implemented behaviors:

- Validate input as declared job model
- Serialize validated job including defaults
- Expose Pydantic JSON schema
- Inspect required payload fields
- Prepare a typed job tuple
- Bound preparation of job groups
- Dispatch validated job at a scheduled instant
- Dispatch typed batch
- Dispatch ordered typed chain
- Apply serialized payload size budget

Run `python -m pytest -q tests/test_typed_job_contracts_20261217.py`.
