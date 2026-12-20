# Bound synchronous assertion polling when clocks stall or regress

Existing module enhancement; review stricter validation boundaries.

```python
eventually(assertion,timeout=2,interval=.05)
```

## Regression contracts
1. success
2. zero
3. stalled
4. regression
5. invalid clock
6. unexpected exception
7. boolean timeout
8. tiny interval
9. deadline
10. retry success

Run `python -m pytest tests/test_testing_eventual_assertions.py tests/test_testing_eventual_assertions_b46.py`.
