# Add bounded transactional broadcast timestamps and channel validation

Existing API enhancement. 

## Regression contracts
1. committed
2. rollback
3. timestamp
4. exact budget
5. oversize
6. bad channel
7. nan payload
8. invalid clock
9. invalid limit
10. no transaction

Run `pytest tests/test_broadcast_transaction_publish.py tests/test_broadcast_transaction_publish_b52.py`.
