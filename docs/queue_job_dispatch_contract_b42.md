# Strengthen queue dispatch with lossless bounded JSON payload admission

Updates existing public functionality and preserves the established API for supported inputs.

```python
dispatch_checked(queue,'mail',{'id':1})
```

## Regression contracts
1. dispatch
2. nested
3. session forwarded
4. unknown handler
5. nonstring key
6. nested nonstring key
7. nonfinite
8. cycle
9. unsupported
10. budget no dispatch

Run `python -m pytest tests/test_queue_job_dispatch_contract.py tests/test_queue_job_dispatch_contract_b42.py`.
