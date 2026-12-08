# Object-level authorization route dependency

Use on read routes with trusted loaders that return fully materialized safe data. Mutations must recheck authorization inside their own write transaction; returned ORM objects may be detached. Policy must explicitly return True.

Run `pytest tests/test_security_object_authorization_dependency.py`.
