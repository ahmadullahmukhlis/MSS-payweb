# Implement bounded model factory batches with per-item defaults

Factory.make_many builds bounded batches with independently evaluated defaults. create_many adds the batch and flushes in the caller's transaction; it never commits independently.
