"""Review and apply an exact, bounded generator plan, including migrations.

The digest detects accidental drift, not malicious modification. Callers
must obtain the expected digest from their own trusted review channel.
"""
from hmac import compare_digest
from pathlib import Path
from hashlib import sha256
import json
import re

from .cli_generator_preview import preview_plan, preview_digest, preview_root, preview_path
from .cli_generators import write_plan

_MAX = 10485760
_DIGEST = re.compile(r"[0-9a-f]{64}")


def generation_manifest(plan, *, root):
    report = preview_plan(plan, root=root, show_source=True, max_bytes=_MAX)
    return {"version": 1, "digest": preview_digest(report), "files": [
        {"path": row["path"], "source": row["source"], "sha256": row["sha256"]}
        for row in report["files"]]}


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest key")
        result[key] = value
    return result


def read_generation_manifest(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= _MAX:
        raise ValueError("Invalid manifest size")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs)
    except (UnicodeError, RecursionError, ValueError):
        raise ValueError("Invalid manifest JSON") from None
    manifest_sources(value)
    return value


def manifest_sources(value):
    if not isinstance(value, dict) or set(value) != {"version", "digest", "files"}:
        raise ValueError("Invalid manifest envelope")
    if type(value["version"]) is not int or value["version"] != 1:
        raise ValueError("Unsupported manifest version")
    if not isinstance(value["digest"], str) or not _DIGEST.fullmatch(value["digest"]):
        raise ValueError("Invalid manifest digest")
    rows = value["files"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("Invalid manifest files")
    sources = {}
    total = 0
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"path", "source", "sha256"}:
            raise ValueError("Invalid manifest row")
        name, source, expected = row["path"], row["source"], row["sha256"]
        path = preview_path(name)
        if name in sources or not isinstance(source, str) or not isinstance(expected, str) or not _DIGEST.fullmatch(expected):
            raise ValueError("Invalid manifest source")
        raw = source.encode("utf-8")
        total += len(raw)
        if total > _MAX or not compare_digest(sha256(raw).hexdigest(), expected):
            raise ValueError("Manifest source differs from digest or exceeds budget")
        if path.suffix == ".py":
            compile(source, name, "exec")
        sources[name] = source
    return sources


def manifest_bytes(value):
    manifest_sources(value)
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(raw) > _MAX:
        raise ValueError("Manifest exceeds byte budget")
    return raw


def manifest_report(value, *, root, expected_digest=None):
    sources = manifest_sources(value)
    report = preview_plan(sources, root=root, show_source=False, max_bytes=_MAX)
    actual = preview_digest(report)
    if not compare_digest(actual, value["digest"]):
        raise ValueError("Manifest digest mismatch")
    if expected_digest is not None and (
        not isinstance(expected_digest, str) or not _DIGEST.fullmatch(expected_digest)
        or not compare_digest(actual, expected_digest)):
        raise ValueError("Manifest differs from approved digest")
    return {**report, "digest": actual}


def apply_generation_manifest(value, *, root, expected_digest):
    if expected_digest is None:
        raise ValueError("Approved digest required")
    report = manifest_report(value, root=root, expected_digest=expected_digest)
    if not report["ready"]:
        raise FileExistsError("Generated paths are no longer available")
    return write_plan(manifest_sources(value), root=preview_root(root))


def load_generation_manifest(path):
    with Path(path).open("rb") as stream:
        return read_generation_manifest(stream.read(_MAX + 1))


def save_generation_manifest(value, path, *, root=None):
    """Write a new manifest without overwriting or occupying a planned source.

    Pass root for project-aware destination checks. External review files
    are supported; the caller must control the output directory.
    """
    raw=manifest_bytes(value)
    path=Path(path)
    if root is not None:
        root=preview_root(root)
        target=path.absolute()
        if any(p.is_symlink() for p in (target,*target.parents)):
            raise ValueError("Manifest path must not use symlinks")
        target=target.resolve()
        for name in manifest_sources(value):
            planned=root/preview_path(name)
            if target==planned or target.is_relative_to(planned) or planned.is_relative_to(target):
                raise ValueError("Manifest destination overlaps a generated path")
    created=False
    try:
        with path.open("xb") as stream:
            created=True
            if stream.write(raw)!=len(raw):raise OSError("Incomplete manifest write")
    except BaseException:
        if created:path.unlink(missing_ok=True)
        raise
    return path
