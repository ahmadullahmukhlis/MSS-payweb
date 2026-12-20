# Add bounded pagination navigation and page contracts

Ten implemented behaviors:

- Clamp out-of-range pages
- Check whether a page exists
- Count remaining records
- Count preceding records
- Resolve one-based item to page
- Reject duplicate page query parameters
- Remove page query without losing filters
- Build ellipsis navigation
- Build simple next/previous links
- Read only one extra item to detect continuation

Run `python -m pytest -q tests/test_pagination_navigation_20261217.py`.
