# Add exact query-aware outbound HTTPX request contracts

Opt-in API; existing defaults unchanged.

```python
from pyweb.testing_httpx_exact_query_contract import QueryContractTransport, QueryRequest
transport=QueryContractTransport([QueryRequest('GET','/items',(('page','1'),))])
```

## Behavior contracts
1. exact
2. order independent
3. duplicates
4. extra
5. missing
6. method
7. path
8. status
9. unconsumed
10. unexpected

Run `python -m pytest tests/test_testing_httpx_exact_query_contract.py`.
