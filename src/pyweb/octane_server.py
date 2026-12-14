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
