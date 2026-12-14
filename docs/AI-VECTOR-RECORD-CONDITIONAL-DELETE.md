# Authorized conditional vector record removal

Remove an explicitly authorized vector record only when the text digest matches and the stored text/vector snapshot has not changed before deletion. This is a content-based optimistic guard, not a monotonic version identifier.

Run `pytest tests/test_ai_vector_record_conditional_delete.py`.
