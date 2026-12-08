# HTTP pagination link construction

Set the returned Link header on offset-paginated API responses. Supply a configured public URL rather than an untrusted Host header. This helper does not query the database or authorize access.

Run `pytest tests/test_api_link_header_pagination.py`.
