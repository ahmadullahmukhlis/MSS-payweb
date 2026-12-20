# Add exact reciprocal rank fusion across authorized search result lists

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_retrieval_rank_fusion import fuse_rankings
# Each ranking must already be scoped to the caller's authorized documents.
fuse_rankings([["a","b"],["c","b"]])
```

## Behavior contracts
1. single ranking
2. consensus
3. tie order
4. score
5. limit
6. empty sources
7. empty ranking
8. duplicate
9. bounded ranking
10. bounded sources

Run `python -m pytest tests/test_ai_retrieval_rank_fusion.py`.
