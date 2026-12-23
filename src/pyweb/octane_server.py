"""Production ASGI server configuration with explicit worker lifecycle limits."""
from dataclasses import dataclass
import ipaddress
import re

@dataclass(frozen=True)
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8000
    workers: int = 2
    max_requests: int = 10000
    concurrency: int = 1000
    keep_alive: int = 5
    graceful_timeout: int = 30

    def __post_init__(self):
        if self.host != "localhost":
            ipaddress.ip_address(self.host)
        for name, low, high in (
            ("port", 1, 65535), ("workers", 1, 64),
            ("max_requests", 1, 10000000), ("concurrency", 1, 100000),
            ("keep_alive", 1, 600), ("graceful_timeout", 1, 600)
        ):
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"Invalid {name}")

    def options(self):
        return dict(host=self.host, port=self.port, workers=self.workers,
                    reload=False, limit_max_requests=self.max_requests,
                    limit_concurrency=self.concurrency,
                    timeout_keep_alive=self.keep_alive,
                    timeout_graceful_shutdown=self.graceful_timeout,
                    proxy_headers=False)

def serve(app_import="main:app", *, config=None, runner=None):
    if not isinstance(app_import, str) or not re.fullmatch(
        r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", app_import
    ):
        raise ValueError("Use a trusted module:attribute import path")
    config = config or ServerConfig()
    if not isinstance(config, ServerConfig):
        raise TypeError("ServerConfig required")
    if runner is None:
        from uvicorn import run as runner
    return runner(app_import, **config.options())

def server_config_document(config):
    from dataclasses import asdict
    if not isinstance(config,ServerConfig):raise TypeError('ServerConfig required')
    return asdict(config)

def server_config_load(document):
    from dataclasses import fields
    if not isinstance(document,dict) or not document.keys()<={f.name for f in fields(ServerConfig)}:raise ValueError('Invalid server configuration')
    return ServerConfig(**document)

def server_config_env(environment,*,prefix='PYWEB_SERVER_'):
    import re
    from dataclasses import fields
    if not isinstance(environment,dict) or not isinstance(prefix,str) or not re.fullmatch(r'[A-Z][A-Z0-9_]*_',prefix):raise ValueError('Invalid environment')
    result={};keys={prefix+f.name.upper():f.name for f in fields(ServerConfig)}
    for k,v in environment.items():
        if not isinstance(k,str) or not k.startswith(prefix):continue
        if k not in keys or not isinstance(v,str):raise ValueError('Invalid server variable')
        field=keys[k]
        if field!='host':
            if not re.fullmatch(r'[1-9][0-9]{0,7}',v):raise ValueError('Invalid server integer')
            v=int(v)
        result[field]=v
    return server_config_load(result)

def server_config_override(config,**overrides):
    return server_config_load({**server_config_document(config),**overrides})

def server_config_changes(before,after):
    a,b=map(server_config_document,(before,after))
    return {k:{'before':a[k],'after':b[k]} for k in a if a[k]!=b[k]}

def server_config_digest(config):
    import hashlib,json
    return hashlib.sha256(json.dumps(server_config_document(config),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def server_config_local(config):
    host=server_config_document(config)['host']
    return host=='localhost' or ipaddress.ip_address(host).is_loopback

def server_require_loopback(config):
    if not server_config_local(config):raise ValueError('Non-loopback binding denied')
    return config

def server_capacity_report(config):
    server_config_document(config)
    return {'workers':config.workers,'per_worker_concurrency':config.concurrency,'configured_concurrency':config.workers*config.concurrency,'max_requests_per_worker':config.max_requests}

def serve_confirmed(app_import,*,config,expected,runner=None):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(server_config_digest(config),expected):raise ValueError('Server configuration changed')
    return serve(app_import,config=config,runner=runner)
