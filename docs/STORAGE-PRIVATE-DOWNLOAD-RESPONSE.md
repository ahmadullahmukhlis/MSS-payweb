# Authorized private file download response

Use from authenticated routes with a trusted authorization callback and application-controlled storage. Translate denied or missing objects into appropriate HTTP responses before streaming. Storage errors during streaming can terminate the response. No public file route is registered.

Run `pytest tests/test_storage_private_download_response.py`.
