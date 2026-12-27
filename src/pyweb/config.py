import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    name: str = 'PyWeb'
    environment: str = 'local'
    debug: bool = False
    database_url: str = 'sqlite:///database/app.sqlite3'
    cors_origins: tuple[str,...] = ()
    @classmethod
    def load(cls, *, env_file=".env"):
        """Read configuration without mutating process-wide environment."""
        return cls.from_sources(env_files=() if env_file is None else (env_file,))

    @classmethod
    def from_mapping(cls, values):
        """Parse a supplied environment mapping without changing process state."""
        from collections.abc import Mapping
        if not isinstance(values, Mapping):
            raise TypeError("Expected environment mapping")
        debug = values.get("APP_DEBUG", "false")
        if not isinstance(debug, str) or debug.strip().lower() not in ("true", "false", "1", "0"):
            raise ValueError("APP_DEBUG must be true, false, 1 or 0")
        origins = values.get("CORS_ORIGINS", "")
        if not isinstance(origins, str):
            raise TypeError("Expected CORS_ORIGINS string")
        return cls(values.get("APP_NAME", "PyWeb"), values.get("APP_ENV", "local"),
                   debug.strip().lower() in ("true", "1"),
                   values.get("DATABASE_URL", "sqlite:///database/app.sqlite3"),
                   tuple(dict.fromkeys(s.strip() for s in origins.split(",") if s.strip()))).validate()

    @classmethod
    def from_sources(cls, *, env_files=(), environment=None):
        """Merge dotenv files in order, then the selected environment; never mutate os.environ."""
        from collections.abc import Mapping
        from dotenv import dotenv_values
        from os import PathLike
        if not isinstance(env_files, (list, tuple)) or len(env_files) > 32 or any(not isinstance(path, (str, PathLike)) for path in env_files):
            raise ValueError("Invalid environment file selection")
        if environment is not None and not isinstance(environment, Mapping):
            raise TypeError("Expected environment mapping")
        values = {}
        for path in env_files:
            values.update({k: v for k, v in dotenv_values(path, interpolate=False).items() if v is not None})
        values.update(os.environ if environment is None else environment)
        return cls.from_mapping(values)

    def with_overrides(self, **changes):
        """Return a validated immutable copy."""
        from dataclasses import replace
        return replace(self, **changes).validate()

    def is_environment(self, *names):
        if not names or any(not isinstance(n, str) or not n for n in names):
            raise ValueError("Expected environment names")
        return self.environment.casefold() in {name.casefold() for name in names}

    def database_driver(self):
        from sqlalchemy.engine import make_url
        from sqlalchemy.exc import ArgumentError
        try:
            return make_url(self.database_url).drivername
        except (ArgumentError, TypeError, ValueError):
            raise ValueError("Invalid database URL") from None

    def database_url_redacted(self):
        """Never disclose user, password, query parameters or database path."""
        return self.database_driver() + "://[redacted]"

    def cors_allows(self, origin):
        """Check explicit configured origins using middleware-compatible exact matching."""
        if not isinstance(origin, str) or not origin:
            raise ValueError("Expected origin")
        return "*" in self.cors_origins or origin in self.cors_origins

    def validate(self):
        from urllib.parse import urlsplit
        for value in (self.name, self.environment):
            if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
                raise ValueError("Invalid application identity")
        if type(self.debug) is not bool or not isinstance(self.database_url, str) or not self.database_url.strip() or any(ord(c) < 32 or ord(c) == 127 for c in self.database_url):
            raise ValueError("Invalid debug or database configuration")
        self.database_driver()
        if not isinstance(self.cors_origins, tuple) or len(self.cors_origins) > 100:
            raise ValueError("Invalid CORS configuration")
        if any(not isinstance(origin, str) for origin in self.cors_origins):
            raise ValueError("Invalid CORS origin")
        if "*" in self.cors_origins and len(self.cors_origins) != 1:
            raise ValueError("Wildcard CORS cannot be mixed with explicit origins")
        for origin in self.cors_origins:
            if not isinstance(origin, str) or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in origin):
                raise ValueError("Invalid CORS origin")
            if origin == "*":
                continue
            parsed = urlsplit(origin)
            if (parsed.scheme not in ("http", "https") or not parsed.hostname or
                    parsed.username is not None or parsed.password is not None or
                    parsed.path or parsed.query or parsed.fragment):
                raise ValueError("Invalid CORS origin")
            _ = parsed.port
        return self

    def assert_production_safe(self):
        """Reject debug and unrestricted CORS in production."""
        self.validate()
        if self.is_environment("production", "prod") and (self.debug or "*" in self.cors_origins):
            raise ValueError("Unsafe production configuration")
        return self

    def public_snapshot(self):
        """Expose non-secret configuration metadata for diagnostics."""
        self.validate()
        return {"name": self.name, "environment": self.environment, "debug": self.debug,
                "database_driver": self.database_driver(), "cors_origin_count": len(self.cors_origins)}
