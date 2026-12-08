# Safe attachment filename policy

Validate display filenames before storing attachments. Generate independent storage identifiers. Extensions do not establish file content or safety; scan uploads and validate media independently.

Run `pytest tests/test_security_upload_filename_policy.py`.
