# Add policy-driven bulk cache population with per-key TTLs

Opt-in API; existing defaults unchanged.

```python
from pyweb.cache_selective_population import selective_population
def load(cache):
    return selective_population(cache,["a"],lambda keys:{k:None for k in keys},lambda k,v:None if v is None else 60)
```

## Behavior contracts
1. hits skip loader
2. missing population
3. deduplication
4. null is hit
5. bypass
6. per key ttl
7. loader contract
8. invalid ttl prevents writes
9. bounded keys
10. empty inventory

Run `python -m pytest tests/test_cache_selective_population.py`.
