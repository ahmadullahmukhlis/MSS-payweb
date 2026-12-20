# mail-memory-transport

In-memory mail transport for isolated tests. Stores MIME snapshots rather than sending network messages; the count limit is not a byte limit.

Import from `pyweb.mail_memory_transport`. Run `python -m pytest tests/test_mail_memory_transport_1506.py`.
