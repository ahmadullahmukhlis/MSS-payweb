# Streaming download digest verification

Use with an existing HTTP streaming client and trusted expected digest. Write to a temporary destination and publish only after successful verification; partial writes remain possible on error. Network timeouts and trusted origin restrictions are separate.

Run `pytest tests/test_http_streamed_response_digest.py`.
