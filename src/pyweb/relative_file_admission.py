"""Resolve an explicitly supplied inventory under a trusted root."""
from pathlib import Path
from itertools import islice
from .filesystem_paths import normalize_relative, resolve_under


def admit_relative_files(root, names, *, maximum=1000, case_sensitive=True,
                         extensions=None):
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid inventory limit")
    if type(case_sensitive) is not bool:
        raise TypeError("Expected boolean case policy")
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected directory root")
    allowed = None if extensions is None else frozenset(e.lower() for e in extensions)
    entries = list(islice(names, maximum + 1))
    if len(entries) > maximum:
        raise ValueError("File inventory exceeds limit")
    result, seen, targets = [], set(), set()
    for name in entries:
        if not isinstance(name, str) or len(name) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in name):
            raise ValueError("Invalid file name")
        normalized = normalize_relative(name)
        key = normalized if case_sensitive else normalized.casefold()
        if key in seen:
            raise ValueError("Duplicate relative file")
        target = resolve_under(root, normalized)
        if not target.is_file() or target in targets:
            raise ValueError("Expected distinct existing file")
        if allowed is not None and target.suffix.lower() not in allowed:
            raise ValueError("File extension not admitted")
        seen.add(key)
        targets.add(target)
        result.append((normalized, target))
    return result
