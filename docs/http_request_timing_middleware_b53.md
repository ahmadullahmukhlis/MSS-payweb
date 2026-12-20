# Make request timing observers failure-isolated without altering responses

Existing API enhancement. 

## Regression contracts
1. completed
2. status
3. unknown route
4. incomplete
5. elapsed
6. bad clock
7. bad observer
8. app error
9. non http
10. nonfinite

Run `pytest tests/test_http_request_timing_middleware.py tests/test_http_request_timing_middleware_b53.py`.
