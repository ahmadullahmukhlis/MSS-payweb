# Add confirmed Scout import checkpoints for resumable indexing

Use import_checkpoint(importer, principal, after=last_confirmed, limit=100) with a trusted scoped ModelImport. Persist the returned next_after only after success. On timeout, reconcile the provider task before retrying; document writes are upserts but concurrent writers can change the indexed snapshot. No automatic durable checkpoint storage is claimed.
