# Add validation base64url payload contract

Module: `pyweb.validation_base64_payload`.

- `encode_unpadded(data,*,maximum=65536)`
- `decode_unpadded(value,*,maximum=65536)`
- `unpadded_valid(value,**limits)`
- `unpadded_text(value,**limits)`
- `unpadded_digest(value,**limits)`
- `unpadded_require_digest(value,digest,**limits)`
- `unpadded_batch(values,*,maximum=65536,max_total=1048576)`
- `unpadded_to_standard(value,*,maximum=65536)`
- `standard_to_unpadded(value,*,maximum=65536)`
- `unpadded_json(value,*,maximum=65536)`

Regression tests provide usage examples. CI execution pending.
