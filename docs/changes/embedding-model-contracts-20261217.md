# Add embedding model contract serialization and vector compatibility

Ten operations:
- `as_dict`
- `from_dict`
- `fingerprint`
- `compatible`
- `with_revision`
- `with_dimensions`
- `validate_vector`
- `validate_vectors`
- `require_compatible`
- `collection_report`

Run `python -m pytest -q tests/test_embedding_model_contracts_20261217.py`. CI pending.
