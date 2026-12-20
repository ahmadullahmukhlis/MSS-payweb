# Add explicitly allowlisted problem response extensions

Opt-in API in `pyweb.problem_extension_projection`. Existing defaults are unchanged.

```python
from pyweb.problem_extension_projection import public_problem
from pyweb.structured_errors import Problem
public_problem(Problem(400, "Bad Request", extensions={"code": "invalid"}), allowed=["code"])
```

## Behavior coverage
1. allowlisted scalar
2. unknown omitted
3. status preserved
4. null preserved
5. nested rejected
6. text budget
7. finite only
8. safe integer
9. policy bound
10. original unchanged

Run: `python -m pytest tests/test_problem_extension_projection.py`.
