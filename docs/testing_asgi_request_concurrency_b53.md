# Bound ASGI request collections and add configurable test deadlines

Existing API enhancement. 

## Regression contracts
1. ordered
2. generator
3. limit
4. deadline
5. error response
6. invalid limit
7. invalid timeout
8. scalar
9. unbounded
10. external

Run `pytest tests/test_testing_asgi_request_concurrency.py tests/test_testing_asgi_request_concurrency_b53.py`.
