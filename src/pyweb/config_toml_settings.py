"""Load application settings from a bounded TOML document."""
from collections.abc import Mapping
import re
import tomllib

from .config import Settings

_FIELDS = {
    "name": ("APP_NAME", str),
    "environment": ("APP_ENV", str),
    "debug": ("APP_DEBUG", bool),
    "database_url": ("DATABASE_URL", str),
    "cors_origins": ("CORS_ORIGINS", list),
}
_PROFILE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


def _table(value):
    if not isinstance(value, dict) or not value.keys() <= _FIELDS.keys():
        raise ValueError("Unexpected TOML settings field")
    result = {}
    for key, item in value.items():
        env_key, kind = _FIELDS[key]
        if type(item) is not kind:
            raise ValueError("Invalid TOML settings type")
        if kind is list:
            if len(item) > 100 or any(type(v) is not str or not v or "," in v for v in item):
                raise ValueError("Invalid CORS origin list")
            result[env_key] = ",".join(item)
        elif kind is bool:
            result[env_key] = "true" if item else "false"
        else:
            if len(item) > 8192:
                raise ValueError("TOML settings value too long")
            result[env_key] = item
    return result


def parse_settings_toml(raw, *, profile=None, environment=None,
                        max_bytes=262144, production_safe=True):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
        raise ValueError("Invalid configuration byte budget")
    if type(production_safe) is not bool:
        raise ValueError("Invalid safety option")
    if type(raw) is not bytes or not 1 <= len(raw) <= max_bytes:
        raise ValueError("Invalid TOML configuration size")
    try:
        document = tomllib.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid TOML configuration") from None
    if not document.keys() <= {"app", "profiles"} or "app" not in document:
        raise ValueError("Expected app settings table")
    values = _table(document["app"])
    profiles = document.get("profiles", {})
    if not isinstance(profiles, dict) or len(profiles) > 64:
        raise ValueError("Invalid profile inventory")
    checked = {}
    for name, data in profiles.items():
        if not _PROFILE.fullmatch(name):
            raise ValueError("Invalid profile name")
        checked[name] = _table(data)
    if profile is not None:
        if not isinstance(profile, str) or profile not in checked:
            raise ValueError("Unknown configuration profile")
        values.update(checked[profile])
    if environment is not None:
        if not isinstance(environment, Mapping):
            raise TypeError("Expected explicit environment mapping")
        for env_key, _ in _FIELDS.values():
            if env_key in environment:
                value = environment[env_key]
                if not isinstance(value, str) or len(value) > 8192:
                    raise ValueError("Invalid environment override")
                values[env_key] = value
    settings = Settings.from_mapping(values)
    return settings.assert_production_safe() if production_safe else settings


def load_settings_toml(path, *, max_bytes=262144, **options):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
        raise ValueError("Invalid configuration byte budget")
    with open(path, "rb") as stream:
        raw = stream.read(max_bytes + 1)
    return parse_settings_toml(raw, max_bytes=max_bytes, **options)
