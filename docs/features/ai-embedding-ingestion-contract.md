# Add ai embedding ingestion contract

API module: `pyweb.ai_embedding_batches`.

- `prepare_records(records,*,max_records=1000,max_text_chars=100000)`
- `record_batches(records,*,batch_size=16,max_records=1000)`
- `validate_vector(vector,*,dimension=None,max_dimension=8192)`
- `validate_batch(vectors,count,*,dimension=None)`
- `prepare_embeddings(embed_batch,records,*,batch_size=16,max_records=1000,max_elements=1000000)`
- `ingest_validated(index,embed_batch,records,**bounds)`
- `embedding_dimension(vector)`
- `embedding_norm(vector)`
- `normalize_embedding(vector)`
- `embedding_plan(records,*,batch_size=16,max_records=1000)`

See regression tests for usage. CI execution pending.
