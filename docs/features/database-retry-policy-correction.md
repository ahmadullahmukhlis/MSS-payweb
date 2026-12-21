# Add database retry policy correction

API module: `pyweb.database_transaction_retry_classification`.

- `retryable_transaction_error(error,*,retry_lock_unavailable=False,mysql=False)`
- `retry_delay(attempt,*,base=.05,cap=1.0)`
- `retry_schedule(attempts,*,base=.05,cap=1.0)`
- `retry_wait_budget(attempts,*,base=.05,cap=1.0)`
- `retry_decision_for_dialect(error,dialect,*,attempt,max_attempts,retry_lock_unavailable=False)`
- `retry_budget_decision(error,dialect,*,attempt,max_attempts,spent,maximum_wait,base=.05,cap=1.0)`
- `mysql_error_number(error)`
- `is_lock_unavailable(error,*,mysql=False)`
- `retryable_for_dialect(error,dialect,*,retry_lock_unavailable=False)`
- `run_retry_transaction(db,callback,*,attempts=3,base=.05,cap=1.0,maximum_wait=10,sleep=None)`

See tests for usage. CI verification pending.
