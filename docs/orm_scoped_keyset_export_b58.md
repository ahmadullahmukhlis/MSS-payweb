# Prevent scoped export broadening and add resumable keyset cursors

Explicit limits or offsets now raise rather than being silently discarded. Use an unpaginated query with predicates and a stable primary key; concurrent changes can affect results.

Ten regression cases.

Run `pytest tests/test_orm_scoped_keyset_export.py tests/test_orm_scoped_keyset_export_b58.py`.
