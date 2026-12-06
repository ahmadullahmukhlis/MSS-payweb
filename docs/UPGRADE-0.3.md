# Upgrade from 0.2.0a3 to 0.3.0a1

This is an alpha, not a production migration guarantee. Keep a backup of your application and database. Stop web processes and queue workers before upgrading. The new migration requeues previously running jobs; reconcile any ambiguous external side effects first. Queue jobs must be idempotent.

Install this version from the extracted framework directory into your application's Python environment:

```sh
uv pip install -e '/absolute/path/to/mss-pyweb[test]'
```

For an existing generated application, update the dependency pin in its pyproject.toml and Docker/CI configuration to 0.3.0a1. Copy `docs/upgrade/0002_framework_services.py` into the application's `database/migrations/` directory. Do not overwrite an existing migration of the same name without checking its contents. Apply `pyweb migrate:status` and `pyweb migrate`. Run `pyweb key:generate` if APP_KEY is not already set. Do not replace an existing encryption key; keep backups securely. For browser sessions and MFA, update main.py to construct Auth as shown below. New projects automatically include these changes.

```python
import os
from pyweb.security import Encryption
from pyweb.advanced import Flags, Metrics
# After Settings.load() and Database construction:
key = os.getenv('APP_KEY')
auth = Auth(db, secure_cookies=settings.environment != 'local',
            encryption=Encryption([key]) if key else None)
flags = Flags(db)
# After application construction:
metrics = Metrics()
metrics.attach(app)
app.container.instance(Flags, flags)
```

In production use HTTPS, APP_ENV=production, APP_DEBUG=false, secure key management, database backups, trusted proxy configuration, and reviewed auth flows. Stop workers before rollback; rollback removes session/account/flag data and lease columns. Existing frontend starters still use bearer tokens, not the new cookie session API. Test locally and review all security-sensitive code before deploying.
