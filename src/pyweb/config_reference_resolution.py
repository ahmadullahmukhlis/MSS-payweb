"""Resolve explicit configuration references without consulting process state."""
from collections.abc import Mapping
from dataclasses import dataclass, field
import re
from types import MappingProxyType
from .config import Settings

_KEY = re.compile(r"[A-Z_][A-Z0-9_]{0,127}")
_TOKEN = re.compile(r"\$\$|\$\{([A-Z_][A-Z0-9_]{0,127})\}")


@dataclass(frozen=True)
class ResolvedConfig:
    values: Mapping = field(repr=False)
    secret_keys: frozenset

    def public_snapshot(self):
        return {k: "[redacted]" if k in self.secret_keys else v
                for k, v in self.values.items()}

    def settings(self):
        return Settings.from_mapping(self.values)


def _checked(values, maximum):
    if not isinstance(values, Mapping) or len(values) > maximum:
        raise ValueError("Invalid configuration inventory")
    result = {}
    for key, value in values.items():
        if not isinstance(key, str) or not _KEY.fullmatch(key) or not isinstance(value, str):
            raise ValueError("Invalid configuration entry")
        if len(value) > 65536 or len(value.encode("utf-8")) > 65536:
            raise ValueError("Configuration entry too large")
        result[key] = value
    return result


def resolve_config(defaults, overrides=None, *, secret_keys=(), max_keys=512,
                   max_depth=32, max_value_bytes=65536, max_total_bytes=1048576):
    for value, limit in ((max_keys, 4096), (max_depth, 64),
                         (max_value_bytes, 1048576), (max_total_bytes, 16777216)):
        if type(value) is not int or not 1 <= value <= limit:
            raise ValueError("Invalid configuration budget")
    values = _checked(defaults, max_keys)
    if overrides is not None:
        values.update(_checked(overrides, max_keys))
    if len(values) > max_keys:
        raise ValueError("Configuration key budget exceeded")
    if not isinstance(secret_keys, (list, tuple, set, frozenset)) or len(secret_keys) > max_keys:
        raise ValueError("Invalid secret inventory")
    if any(not isinstance(k, str) or k not in values for k in secret_keys):
        raise ValueError("Unknown secret key")
    tainted = set(secret_keys)
    resolved, heights = {}, {}
    active = set()
    total = 0

    def resolve(key):
        nonlocal total
        if key in active:
            raise ValueError("Configuration reference cycle")
        if key not in values:
            raise ValueError("Unknown configuration reference")
        if key in resolved:
            if len(active) + heights[key] > max_depth:
                raise ValueError("Configuration reference depth exceeded")
            return resolved[key]
        if len(active) >= max_depth:
            raise ValueError("Configuration reference depth exceeded")
        active.add(key)
        try:
            raw = values[key]
            chunks = []
            length = 0
            height = 1
            cursor = 0

            def append(piece):
                nonlocal length
                length += len(piece.encode("utf-8"))
                if length > max_value_bytes:
                    raise ValueError("Expanded configuration value too large")
                chunks.append(piece)

            while cursor < len(raw):
                index = raw.find("$", cursor)
                if index < 0:
                    append(raw[cursor:])
                    break
                append(raw[cursor:index])
                match = _TOKEN.match(raw, index)
                if match is None:
                    raise ValueError("Invalid configuration reference syntax")
                target = match.group(1)
                if target is None:
                    append("$")
                else:
                    append(resolve(target))
                    height = max(height, heights[target] + 1)
                    if target in tainted:
                        tainted.add(key)
                cursor = match.end()
            total += length
            if total > max_total_bytes:
                raise ValueError("Expanded configuration inventory too large")
            resolved[key] = "".join(chunks)
            heights[key] = height
            return resolved[key]
        finally:
            active.remove(key)

    for key in values:
        resolve(key)
    return ResolvedConfig(MappingProxyType(dict(resolved)), frozenset(tainted))
