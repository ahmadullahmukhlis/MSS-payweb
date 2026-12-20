# Verify rollback of custom transaction probes without committing changes

Callbacks must not commit, roll back, or perform externally visible side effects. The probe detects early transaction termination but cannot undo an explicit commit.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_transaction_callback_safety.py tests/test_database_transaction_callback_safety_b56.py`.
