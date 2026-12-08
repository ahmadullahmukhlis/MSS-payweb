# Non-enumerating password recovery request API

Mount with a trusted recovery delivery adapter. Uniform HTTP responses reduce direct enumeration, but synchronous delivery and database timing can still leak account existence. Use asynchronous delivery, bounded distributed throttling, and monitored delivery failures before production. No token is returned.

Run `pytest tests/test_auth_password_recovery_request_api.py`.
