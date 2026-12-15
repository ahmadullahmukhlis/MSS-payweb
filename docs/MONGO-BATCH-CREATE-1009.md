# Implement bounded tenant-scoped bulk document creation

Documents.create_many validates up to 100 documents and a one MiB aggregate budget before inserting. It returns generated identities in input order. Ordered MongoDB inserts can partially succeed on provider errors; this method is not a transaction.
