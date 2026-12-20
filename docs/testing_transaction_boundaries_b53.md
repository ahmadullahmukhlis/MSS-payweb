# Fix SQLite savepoint isolation and add count-preservation checks on exceptions

Existing API enhancement. assert_no_changes checks row counts only, not modifications that preserve row count.

## Regression contracts
1. flush
2. commit
3. multiple commits
4. preserve
5. exception
6. count unchanged
7. count changed
8. operation error
9. change then error
10. invalid policy

Run `pytest tests/test_testing_transaction_boundaries.py tests/test_testing_transaction_boundaries_b53.py`.
