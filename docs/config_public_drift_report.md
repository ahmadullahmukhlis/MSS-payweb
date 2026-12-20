# Add secret-free public configuration drift reports

Opt-in API; existing defaults unchanged.

```python
from pyweb.config import Settings
from pyweb.config_public_drift_report import public_drift
public_drift(Settings(environment="production"),Settings(environment="local"))
```

## Behavior contracts
1. equal settings
2. name change
3. environment critical
4. debug critical
5. cors order
6. cors drift
7. database ignored
8. secret field denied
9. custom critical
10. field order

Run `python -m pytest tests/test_config_public_drift_report.py`.
