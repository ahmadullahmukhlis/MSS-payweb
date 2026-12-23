"""Install and inspect the packaged Precognition client without partial publication."""
import hashlib
import hmac
import os
import stat
import tempfile
from importlib.resources import files
from pathlib import Path

NAME = "precognition.mjs"
MAX_BYTES = 1024 * 1024


def asset_bytes():
    resource = files("pyweb").joinpath("templates", "precognition", "client.mjs.tmpl")
    with resource.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Invalid packaged asset size")
    data.decode("utf-8")
    return data


def asset_digest():
    return hashlib.sha256(asset_bytes()).hexdigest()


def _target(directory):
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected asset directory")
    return root / NAME


def _existing_digest(target):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    if target.is_symlink():
        raise ValueError("Symbolic links are not supported")
    try:
        fd = os.open(target, flags)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Expected regular asset file")
        data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Installed asset exceeds inspection budget")
    return hashlib.sha256(data).hexdigest()


def inspect_asset(directory):
    target = _target(directory)
    expected = asset_digest()
    actual = _existing_digest(target)
    return {"path": str(target), "sha256": expected, "installed_sha256": actual,
            "exists": actual is not None, "matches": actual is not None and
            hmac.compare_digest(actual, expected)}


def verify_asset(directory):
    return inspect_asset(directory)["matches"]


def plan_install(directory, *, overwrite=False, skip_identical=False):
    if type(overwrite) is not bool or type(skip_identical) is not bool:
        raise ValueError("Invalid installation policy")
    report = inspect_asset(directory)
    if report["matches"] and skip_identical:
        action = "skip"
    elif not report["exists"]:
        action = "create"
    elif overwrite:
        action = "replace"
    else:
        action = "conflict"
    return {**report, "action": action}


def install(directory, *, overwrite=False, skip_identical=False, expected_sha256=None):
    if type(overwrite) is not bool or type(skip_identical) is not bool:
        raise ValueError("Invalid installation policy")
    data = asset_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None:
        import re
        if not isinstance(expected_sha256, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256):
            raise ValueError("Invalid expected digest")
        if not hmac.compare_digest(digest, expected_sha256.lower()):
            raise ValueError("Packaged asset digest mismatch")
    target = _target(directory)
    current = _existing_digest(target)
    if skip_identical and current is not None and hmac.compare_digest(current, digest):
        return target
    if current is not None and not overwrite:
        raise FileExistsError(target)
    fd, temporary = tempfile.mkstemp(prefix=".precognition-", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), 0o644)
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(temporary, target)
        else:
            os.link(temporary, target)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return target
