# Add explicit digest verification before content-addressed publication

The writer must provide appropriate atomicity; digest verification alone does not enforce immutable storage.

Ten regression cases.

Run `pytest tests/test_storage_content_addressed.py tests/test_storage_content_addressed_b64.py`.
