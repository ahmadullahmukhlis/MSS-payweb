# RFC 9457 problem responses

Install install_problem_handler(app) on the existing Application to normalize HTTP errors. It suppresses raw exception detail and preserves selected protocol headers. Use problem() for explicit public application errors; validation errors and unhandled exceptions keep their existing handlers.

Run `pytest tests/test_http_problem_details.py`.
