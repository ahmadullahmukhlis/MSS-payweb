# Expose authorized Pennant matrix decision reasons without repeated queries

Existing module enhancement; use trusted application callbacks.

```python
feature_matrix(flags,actor,subjects,names,resolve_subject=resolve,authorize=authorize,include_reasons=True)
```

## Regression contracts
1. rollout
2. override
3. eligibility priority
4. disabled rollout
5. legacy
6. denied
7. missing subject
8. unknown feature
9. duplicate subject
10. invalid mode

Run `python -m pytest tests/test_pennant_matrix_b45.py`.
