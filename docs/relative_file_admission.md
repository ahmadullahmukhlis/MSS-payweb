# Add bounded root-relative file selection and collision checks

Opt-in API in `pyweb.relative_file_admission`. Existing defaults are unchanged.

```python
from pyweb.relative_file_admission import admit_relative_files
admit_relative_files("/trusted/import", ["a.txt"], extensions=[".txt"])
```

## Behavior coverage
1. valid file
2. preserved order
3. traversal rejected
4. missing file
5. directory rejected
6. normalized duplicate
7. extension allowlist
8. bounded inventory
9. symlink escape
10. control rejected

Run: `python -m pytest tests/test_relative_file_admission.py`.
