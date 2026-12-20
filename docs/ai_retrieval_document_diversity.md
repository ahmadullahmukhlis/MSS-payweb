# Add document-diverse retrieval selection with score and per-document budgets

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_retrieval_document_diversity import diverse_hits
# Apply authorization filters before selecting diverse_hits.
diverse_hits([{"id":"1","document":"doc","score":0.8}])
```

## Behavior contracts
1. rank
2. document quota
3. multiple documents
4. quota override
5. threshold
6. limit
7. tie order
8. duplicates
9. invalid score
10. inventory limit

Run `python -m pytest tests/test_ai_retrieval_document_diversity.py`.
