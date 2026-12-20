# MSS PyWeb hashing

Argon2 password hashing and rehash detection. Illuminate-inspired companion.

Passwords uses Argon2's library defaults for new hashes and rejects excessive work factors before verification. The test suite uses deliberately cheap parameters only for tests. Use the default production hasher, rate limit login attempts, and never log passwords.

Build with `python -m build packages/hashing` and install with matching core wheel. Not published to PyPI. Full Laravel parity is not claimed.
