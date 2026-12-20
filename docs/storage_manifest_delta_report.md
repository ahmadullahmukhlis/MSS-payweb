# Add validated checksum manifest delta reports

Opt-in API; existing defaults unchanged.

```python
from pyweb.storage_manifest_delta_report import manifest_delta
# Supply inventories from storage_checksum_manifest.manifest.
manifest_delta(previous,current)
```

## Behavior contracts
1. added
2. removed
3. checksum change
4. size change
5. unchanged
6. net bytes
7. ordered
8. invalid hash
9. negative size
10. inventory limit

Run `python -m pytest tests/test_storage_manifest_delta_report.py`.
