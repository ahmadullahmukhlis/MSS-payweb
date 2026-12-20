# Add authenticated storage checksum inventory envelopes

Opt-in API; existing defaults unchanged.

```python
from pyweb.storage_authenticated_manifest import ManifestSigner
# Use dedicated secret bytes from trusted application configuration.
# envelope=ManifestSigner(secret,scope="backup").capture(storage,["report.json"])
# Authentication does not provide confidentiality or replay prevention.
```

## Behavior contracts
1. roundtrip
2. canonical order
3. tampered size
4. tampered filename
5. wrong scope
6. wrong secret
7. invalid signature
8. short key
9. invalid metadata
10. capture

Run `python -m pytest tests/test_storage_authenticated_manifest.py`.
