# ASGI response payload size observation

Observe response body bytes without buffering or recording content. Middleware placement determines whether compressed or uncompressed bytes are observed. ASGI send completion does not prove client receipt.

Run `pytest tests/test_monitoring_asgi_response_byte_count.py`.
