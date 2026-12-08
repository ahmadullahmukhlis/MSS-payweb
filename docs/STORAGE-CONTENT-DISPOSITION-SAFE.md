# Safe attachment response metadata

Use for application-authorized downloads when constructing Content-Disposition. Produces an ASCII fallback and RFC 8187 UTF-8 filename. Does not validate media type, content safety or disk access.

Run `pytest tests/test_storage_content_disposition_safe.py`.
