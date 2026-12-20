# Add strict typed scalar configuration file validation

Opt-in API; existing defaults unchanged.

```python
from pyweb.deployment_typed_config_file import ConfigField, load_typed_config
load_typed_config('app.json',{'name':ConfigField(str)})
```

## Behavior contracts
1. valid
2. missing
3. optional
4. unknown
5. wrong type
6. bool not int
7. duplicate
8. nonfinite
9. byte budget
10. invalid schema

Run `python -m pytest tests/test_deployment_typed_config_file.py`.
