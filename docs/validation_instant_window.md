# Add UTC-normalized temporal admission windows

Opt-in API in `pyweb.validation_instant_window`. Existing defaults are unchanged.

```python
from pyweb.validation_instant_window import InstantWindow
InstantWindow("2026-01-01T00:00:00Z", "2026-01-01T01:00:00Z").contains("2026-01-01T00:30:00Z")
```

## Behavior coverage
1. inclusive start
2. exclusive end
3. inclusive end
4. offset equivalence
5. before start
6. naive rejected
7. reversed window
8. duration budget
9. remaining clamped
10. remaining before start

Run: `python -m pytest tests/test_validation_instant_window.py`.
