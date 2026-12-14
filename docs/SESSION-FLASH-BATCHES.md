# Atomic session flash batches

SessionFlash.put_many(request, mapping) writes 1–32 entries in one authenticated, CSRF-protected transaction. It validates all keys and serialized values before writing (8 KiB per entry, 32 KiB total). Existing keys are replaced.

SessionFlash.pull_many(request, names) consumes a unique list of 1–32 keys in one GET transaction, omitting missing keys and preserving stored null values. It uses the existing session-row lock to coordinate with other flash operations and logout. Return consuming GET responses with Cache-Control: no-store. As with single-key flash, do not store secrets in flash entries. No schema migration is necessary.
