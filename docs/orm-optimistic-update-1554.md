# orm-optimistic-update

Execute version-checked SQLAlchemy updates within an existing transaction. Supply trusted mapped field names and a unique identity. Roll back on any error. Does not commit implicitly.

Import from `pyweb.orm_optimistic_update`. Run `python -m pytest tests/test_orm_optimistic_update_1554.py`.
