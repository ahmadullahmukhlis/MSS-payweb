# Unsupported request content encoding guard

Use for services that intentionally accept only uncompressed request bodies. Configure upstream proxies consistently and enforce body limits independently; this guard does not decompress or inspect request content.

Run `pytest tests/test_security_request_content_encoding_policy.py`.
