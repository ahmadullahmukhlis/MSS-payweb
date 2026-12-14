# ASGI response status and latency metrics

Install ASGI middleware with a trusted nonblocking metrics recorder. Records route templates instead of raw paths and observes completion of response bodies. Recorder failures are isolated. Mounted applications may require additional route labeling.

Run `pytest tests/test_monitoring_asgi_response_status_metrics.py`.
