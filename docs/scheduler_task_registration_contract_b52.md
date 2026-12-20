# Bound scheduler task registration and expose readiness snapshots

Existing API enhancement; review stricter input validation.

## Regression contracts
1. register
2. forward
3. duplicate
4. capacity
5. missing
6. require
7. ready
8. snapshot
9. invalid interval
10. invalid capacity

Run `pytest tests/test_scheduler_task_registration_contract.py tests/test_scheduler_task_registration_contract_b52.py`.
