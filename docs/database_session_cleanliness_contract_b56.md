# Expose session cleanliness diagnostics and optional net-change detection

The net-only option checks SQLAlchemy tracked ORM modifications, not raw SQL changes.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_session_cleanliness_contract.py tests/test_database_session_cleanliness_contract_b56.py`.
