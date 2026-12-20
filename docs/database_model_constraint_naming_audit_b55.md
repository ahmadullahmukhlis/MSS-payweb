# Add duplicate constraint-name diagnostics and configurable primary-key coverage

Existing database API enhancement, with ten regression cases covering normal, boundary and invalid inputs. Duplicate names are grouped by schema for diagnostics; uniqueness requirements vary by database.

Run `pytest tests/test_database_model_constraint_naming_audit.py tests/test_database_model_constraint_naming_audit_b55.py`.
