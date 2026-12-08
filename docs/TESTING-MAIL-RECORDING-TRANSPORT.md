# Recording mail transport for integration tests

Inject RecordingMailer in place of the existing Mailer in local integration tests. It records messages without SMTP or network activity. Use synthetic addresses and content; the in-memory recording is not designed for concurrent production workers.

Run `pytest tests/test_testing_mail_recording_transport.py`.
