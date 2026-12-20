# Add active and expired browser session counts with deterministic clocks

Counts use one aggregate query and expose no session identifiers.

Ten regression cases added.

Run `pytest tests/test_auth_session_inventory.py tests/test_auth_session_inventory_b61.py`.
