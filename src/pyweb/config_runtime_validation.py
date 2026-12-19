from urllib.parse import urlsplit
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from .core import ServiceProvider
from .config import Settings

def validate_production(settings):
    errors=[]
    if settings.environment.lower() not in ("production","prod"):return errors
    if settings.debug:errors.append("Debug must be disabled")
    try:
        url=make_url(settings.database_url)
        valid=url.get_backend_name()!="sqlite" and bool(url.database)
    except (ArgumentError,TypeError,ValueError,AttributeError):valid=False
    if not valid:errors.append("Configure a production database")
    for origin in settings.cors_origins:
        try:
            parsed=urlsplit(origin)
            port=parsed.port
            valid=parsed.scheme=="https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None and not parsed.query and not parsed.fragment and parsed.path in ("","/") and (port is None or port>0) and not any(c.isspace() or ord(c)<32 or ord(c)==127 or c in "\\?#" for c in origin)
        except (ValueError,TypeError,AttributeError):valid=False
        if not valid:errors.append("Invalid production CORS origin")
    return errors

class ProductionSettingsProvider(ServiceProvider):
    def boot(self,app):
        errors=validate_production(app.settings)
        if errors:raise RuntimeError("; ".join(sorted(set(errors))))
