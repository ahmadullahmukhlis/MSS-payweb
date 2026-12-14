# Add authorized bounded Scout document deletion batches

Use delete_documents(engine, principal, ids, authorize) for a trusted index. Every identifier is validated and authorized before submitting a single bounded provider request. Wait for the returned task using wait_task; submission is not deletion confirmation. Reconcile against the authoritative database to avoid deleting newly recreated records.
