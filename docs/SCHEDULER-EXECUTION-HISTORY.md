# Persistent scheduler execution history

Wrap synchronous callbacks registered with Scheduler or DistributedScheduler. Install the history table through a reviewed migration. Crashed processes may leave running records; history is observational and not an execution lock. Database errors can prevent or obscure callback completion; do not use this as a billing audit ledger.

Run `pytest tests/test_scheduler_execution_history.py`.
