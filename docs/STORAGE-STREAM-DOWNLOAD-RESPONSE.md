# Bounded authorized streaming attachment response

Use in authenticated routes with a trusted object-level authorization callback. The bounded snapshot is read into memory before sending response chunks to avoid partial over-limit downloads. This is not an unbounded file streaming implementation.

Run `pytest tests/test_storage_stream_download_response.py`.
