from urllib.parse import urlsplit
from .core import ServiceProvider
from .config import Settings

def validate_production(settings):
    errors=[]
    if settings.environment.lower() not in ("production","prod"):return errors
    if settings.debug:errors.append("Debug must be disabled")
    if not settings.database_url or settings.database_url.startswith("sqlite"):errors.append("Configure a production database")
    for origin in settings.cors_origins:
        try:
            parsed=urlsplit(origin)
            valid=parsed.scheme=="https" and bool(parsed.hostname) and not parsed.username and not parsed.password and not parsed.query and not parsed.fragment and parsed.path in ("","/")
        except ValueError:valid=False
        if not valid:errors.append("Invalid production CORS origin")
    return errors

class ProductionSettingsProvider(ServiceProvider):
    def boot(self,app):
        errors=validate_production(app.settings)
        if errors:raise RuntimeError("; ".join(sorted(set(errors))))
