from urllib.parse import urlsplit
from .core import ServiceProvider
from .config import Settings

def validate_production(settings):
    errors=[]
    if settings.environment.lower() not in ("production","prod"):return errors
    if settings.debug:errors.append("Debug must be disabled")
    if not isinstance(settings.database_url,str) or not settings.database_url.strip() or settings.database_url.strip().lower().startswith("sqlite"):errors.append("Configure a production database")
    for origin in settings.cors_origins:
        try:
            parsed=urlsplit(origin)
            valid=(parsed.scheme=="https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None
                   and "?" not in origin and "#" not in origin and "\\" not in origin
                   and not any(c.isspace() or ord(c)<32 or ord(c)==127 for c in origin)
                   and parsed.path in ("","/") and (parsed.port is None or 1<=parsed.port<=65535) and not parsed.netloc.endswith(":"))
        except (ValueError,TypeError,AttributeError):valid=False
        if not valid:errors.append("Invalid production CORS origin")
    return errors

class ProductionSettingsProvider(ServiceProvider):
    def boot(self,app):
        errors=validate_production(app.settings)
        if errors:raise RuntimeError("; ".join(sorted(set(errors))))
