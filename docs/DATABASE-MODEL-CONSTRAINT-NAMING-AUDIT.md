# ORM metadata constraint naming audit

Audit metadata before generating migrations. Naming conventions should be configured before defining models; this helper does not rename existing constraints.

Run `pytest tests/test_database_model_constraint_naming_audit.py`.
