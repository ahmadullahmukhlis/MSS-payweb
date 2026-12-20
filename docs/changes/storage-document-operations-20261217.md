# Add bounded storage JSON document operations

Ten implemented behaviors:

- Read strict JSON rejecting duplicate keys
- Write only object documents
- Read only object documents
- Write only array documents
- Read strict array documents
- Project selected JSON fields
- Require declared document fields
- Copy validated JSON document
- Compute canonical document digest
- Compare stored and expected JSON semantically

Run `python -m pytest -q tests/test_storage_document_operations_20261217.py`.
