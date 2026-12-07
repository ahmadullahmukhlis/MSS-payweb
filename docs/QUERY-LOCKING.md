# query-locking

Opt-in APIs in `pyweb.query_locking`.

Requires caller-managed transactions. SQL compilation tests only; actual row-lock behavior and server version support must be verified.

- `for_update`
- `nowait`
- `skip_locked`
- `shared_lock`
- `shared_nowait`
- `shared_skip_locked`
- `key_share`
- `no_key_update`
- `lock_model`
- `lock_model_nowait`
- `lock_first`
- `lock_many`

Run `python -m pytest -q tests/test_query_locking.py`.
