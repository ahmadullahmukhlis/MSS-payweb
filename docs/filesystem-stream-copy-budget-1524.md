# filesystem-stream-copy-budget

Copy binary streams with bounded size and chunk count reporting. A failed copy may leave partial output; use a staging destination when atomicity is required.

Import from `pyweb.filesystem_stream_copy_budget`. Run `python -m pytest tests/test_filesystem_stream_copy_budget_1524.py`.
