# Add embedding batch validation

Module: `pyweb.ai_embedding_input_byte_limit`.

- `embedding_vector(value,*,dimension)`
- `embedding_vectors(values,*,dimension,max_items=100)`
- `embed_validated(provider,text,*,dimension,max_bytes=16384)`
- `embed_validated_batch(provider,texts,*,dimension,**limits)`
- `deduplicate_inputs(texts,**limits)`
- `embed_deduplicated(provider,texts,*,dimension,**limits)`
- `input_digest(text,*,max_bytes=16384)`
- `input_batch_digests(texts,**limits)`
- `embedding_input_plan(texts,**limits)`
- `embed_authorized_validated(provider,texts,*,actor,authorize,dimension,**limits)`

Regression tests provide usage examples. CI execution pending.
