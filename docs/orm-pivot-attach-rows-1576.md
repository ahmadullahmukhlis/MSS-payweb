# orm-pivot-attach-rows

Insert deduplicated pivot rows in the caller's transaction. Existing rows may trigger uniqueness errors; use database constraints and roll back on failures. Caller must authorize both identities.

Import from `pyweb.orm_pivot_attach_rows`. Run `python -m pytest tests/test_orm_pivot_attach_rows_1576.py`.
