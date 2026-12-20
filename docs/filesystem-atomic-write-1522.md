# filesystem-atomic-write

Atomically replace a file in a trusted directory. Uses a temporary file and fsync; directory durability and access authorization are caller responsibilities.

Import from `pyweb.filesystem_atomic_write`. Run `python -m pytest tests/test_filesystem_atomic_write_1522.py`.
