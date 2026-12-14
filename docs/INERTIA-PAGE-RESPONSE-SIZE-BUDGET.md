# Inertia page response size enforcement

Use BoundedInertia in place of Inertia to reject oversized rendered responses. This is an output budget rather than a memory allocation limit; loaders must enforce their own data limits.

Run `pytest tests/test_inertia_page_response_size_budget.py`.
