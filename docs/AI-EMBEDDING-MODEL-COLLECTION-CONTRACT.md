# Persistent vector embedding model compatibility contract

Namespace persistent vector collections by model identity, dimensions and revision to prevent accidental mixing across embedding migrations. This is not authentication; namespace selection must be authorized separately. Existing records are not migrated automatically.

Run `pytest tests/test_ai_embedding_model_collection_contract.py`.
