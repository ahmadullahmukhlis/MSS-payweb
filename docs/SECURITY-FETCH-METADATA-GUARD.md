# Browser Fetch Metadata mutation guard

Apply as defense in depth on browser mutation routes alongside CSRF tokens and origin checks. Missing metadata is accepted for older or nonbrowser clients. Same-site origins are not necessarily trusted; do not use this as sole CSRF protection.

Run `pytest tests/test_security_fetch_metadata_guard.py`.
