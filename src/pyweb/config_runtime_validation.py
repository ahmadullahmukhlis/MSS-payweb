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
        raw=settings.database_url
        if not isinstance(raw,str) or not raw.strip() or raw!=raw.strip():raise ValueError("Invalid database URL")
        url=make_url(raw)
        valid=url.get_backend_name()!="sqlite" and bool(url.database)
    except (ArgumentError,TypeError,ValueError,AttributeError):valid=False
    if not valid:errors.append("Configure a production database")
    for origin in settings.cors_origins:
        try:
            parsed=urlsplit(origin)
            port=parsed.port
            valid=parsed.scheme=="https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None and not parsed.query and not parsed.fragment and parsed.path in ("","/") and (port is None or 1<=port<=65535) and not parsed.netloc.endswith(":") and not any(c.isspace() or ord(c)<32 or ord(c)==127 or c in "\\?#" for c in origin)
        except (ValueError,TypeError,AttributeError):valid=False
        if not valid:errors.append("Invalid production CORS origin")
    return errors

class ProductionSettingsProvider(ServiceProvider):
    def boot(self,app):
        errors=validate_production(app.settings)
        if errors:raise RuntimeError("; ".join(sorted(set(errors))))

def is_production(settings):
    return isinstance(settings.environment,str) and settings.environment.lower() in ("production","prod")

def canonical_origin(origin):
    if not isinstance(origin,str) or not origin.isascii() or any(ord(c)<=32 or ord(c)==127 for c in origin):
        raise ValueError("Invalid origin")
    p=urlsplit(origin)
    if p.scheme!="https" or p.netloc.endswith(":") or any(c in origin for c in ("?", "#", chr(92))) or not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment or p.path not in ("","/"):
        raise ValueError("Invalid origin")
    import ipaddress,re
    host=p.hostname
    try:
        addr=ipaddress.ip_address(host)
        host=f"[{addr.compressed}]" if addr.version==6 else str(addr)
    except ValueError:
        if len(host)>253 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",label) for label in host.split(".")):
            raise ValueError("Invalid origin host")
    port=p.port
    if port is not None and not 1<=port<=65535:raise ValueError("Invalid origin port")
    return "https://"+host+(":"+str(port) if port not in (None,443) else "")

def validate_origins(origins):
    if not isinstance(origins,(list,tuple)) or len(origins)>100:
        raise ValueError("Invalid origin selection")
    result=tuple(canonical_origin(o) for o in origins)
    if len(set(result))!=len(result):
        raise ValueError("Duplicate origin")
    return result

def database_scheme(settings):
    value=settings.database_url
    if not isinstance(value,str) or not value:
        raise ValueError("Database URL missing")
    scheme=urlsplit(value).scheme.lower().split("+")[0]
    if scheme not in ("postgresql","postgres","mysql","mariadb","sqlite","mssql","oracle"):
        raise ValueError("Unsupported database scheme")
    return scheme

def production_issues(settings):
    if not is_production(settings):
        return ()
    issues=[]
    if settings.debug is not False:
        issues.append("debug_enabled")
    try:
        if database_scheme(settings)=="sqlite":
            issues.append("sqlite_database")
    except ValueError:
        issues.append("invalid_database")
    try:
        validate_origins(settings.cors_origins)
    except ValueError:
        issues.append("invalid_origins")
    return tuple(issues)

def production_report(settings):
    issues=production_issues(settings)
    return {"production":is_production(settings),"ready":not issues,"issues":issues}

def require_production(settings):
    report=production_report(settings)
    if not report["production"] or not report["ready"]:
        raise RuntimeError("Production settings policy failed")
    return settings

def origin_changes(previous,current):
    a,b=set(validate_origins(previous)),set(validate_origins(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def settings_readiness(settings):
    return is_production(settings) and not production_issues(settings)

class StrictProductionProvider(ServiceProvider):
    def boot(self,app):
        require_production(app.settings)

def production_database_contract(settings):
    try:
        raw=settings.database_url
        if not isinstance(raw,str) or not raw.strip() or raw!=raw.strip(): raise ValueError('Invalid URL')
        url=make_url(raw);backend=url.get_backend_name()
        if backend not in ('postgresql','mysql','mariadb','mssql','oracle') or not url.database: raise ValueError('Invalid database')
    except (ArgumentError,TypeError,ValueError,AttributeError): raise ValueError('Production database invalid') from None
    return {'backend':backend,'database_configured':True}

def production_origin_contract(settings,*,required=()):
    rows=validate_origins(settings.cors_origins);wanted=validate_origins(required)
    if not set(wanted)<=set(rows): raise ValueError('Required origin missing')
    return rows

def production_release_issues(settings,*,required_origins=()):
    issues=[]
    if not is_production(settings): issues.append('environment')
    if settings.debug is not False: issues.append('debug')
    try: production_database_contract(settings)
    except ValueError: issues.append('database')
    try: production_origin_contract(settings,required=required_origins)
    except ValueError: issues.append('origins')
    return tuple(issues)

def production_release_report(settings,**options):
    issues=production_release_issues(settings,**options)
    return {'ready':not issues,'issues':issues}

def production_release_gate(settings,**options):
    if not production_release_report(settings,**options)['ready']: raise RuntimeError('Production release denied')
    return settings

def production_safe_inventory(settings):
    production_release_gate(settings)
    return {'environment':'production','debug':False,'database':production_database_contract(settings),'origins':production_origin_contract(settings)}

def production_configuration_digest(settings):
    import hashlib,json
    return hashlib.sha256(json.dumps(production_safe_inventory(settings),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def production_require_digest(settings,expected):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or not hmac.compare_digest(production_configuration_digest(settings),expected): raise ValueError('Configuration mismatch')
    return settings

def production_inventory_changes(before,after):
    a,b=map(production_safe_inventory,(before,after))
    return {'database_changed':a['database']!=b['database'],'origins':origin_changes(a['origins'],b['origins'])}

def production_release_dependency(*,required_origins=()):
    rows=validate_origins(required_origins)
    return lambda settings:production_release_gate(settings,required_origins=rows)
