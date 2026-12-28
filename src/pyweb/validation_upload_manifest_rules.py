"""Verify upload manifests against declared folder and file budgets. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from collections import Counter
from unicodedata import normalize


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"path", "size"}.issubset(row):
            return None
        path, size = row["path"], row["size"]
        if type(path) is not str or not 1 <= len(path.strip()) <= 128:
            return None
        if type(size) is not int or abs(size) >= 2**63:
            return None
        if not ("\x00" not in path and size >= 0 and "\\" not in path and all(part not in ("", ".", "..") for part in path.split("/"))):
            return None
        result.append((path, size))
    return result


def total_bytes(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(s for _, s in x) <= maximum

    return Rule(check, "Invalid total bytes.")


def suffix_limit(limits):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(s <= limits.get(p.rsplit(".", 1)[-1].lower(), -1) and "." in p.rsplit("/", 1)[-1] for p, s in x)

    return Rule(check, "Invalid suffix limit.")


def portable_names():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({normalize("NFC", p).casefold() for p, _ in x}) == len(x)

    return Rule(check, "Invalid portable names.")


def folder_budget(limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        used = Counter()
        for p, s in x:
            p = normalize("NFC", p).casefold()
            used[p.partition("/")[0] if "/" in p else ""] += s
        return max(used.values()) <= limit

    return Rule(check, "Invalid folder budget.")


def file_directory_conflicts():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        paths = {normalize("NFC", p).casefold() for p, _ in x}
        return not any(b.startswith(a + "/") for a in paths for b in paths)

    return Rule(check, "Invalid file directory conflicts.")
