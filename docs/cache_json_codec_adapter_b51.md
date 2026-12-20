# Reject ambiguous JSON cache envelopes and enforce bounded nesting

Existing API enhancement. 

## Regression contracts
1. roundtrip
2. default
3. null
4. duplicate
5. nonfinite
6. nan
7. key type
8. budget
9. depth
10. forget

Run `pytest tests/test_cache_json_codec_adapter.py tests/test_cache_json_codec_adapter_b51.py`.
