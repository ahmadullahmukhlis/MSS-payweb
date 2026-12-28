"""Generate the initial application key without exposing it through .env permissions."""
import os
import stat
import tempfile
from io import StringIO
from pathlib import Path
from dotenv.parser import parse_stream


def generate_application_key(path, generate):
    """Update a regular, single-link .env in a trusted project directory.

    Existing keys are never rotated here. Stage private bytes before replacing
    the file; reject symlinks, duplicate keys, malformed dotenv and observed
    concurrent modifications.
    """
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("Expected a regular, single-link .env file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
                 getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not os.path.samestat(before, info):
            raise ValueError("Environment file changed")
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise ValueError("Environment file exceeds budget")
    data = raw.decode("utf-8", errors="strict")
    bindings = tuple(parse_stream(StringIO(data)))
    if any(binding.error for binding in bindings):
        raise ValueError("Malformed environment file")
    existing = [binding for binding in bindings if binding.key == "APP_KEY"]
    if len(existing) > 1 or any(binding.value != "" for binding in existing):
        raise ValueError("APP_KEY already exists or is ambiguous; rotation requires explicit data migration")
    key = generate()
    if type(key) is not str or not key or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-=" for c in key):
        raise ValueError("Invalid application encryption key")
    if existing:
        data = "".join("APP_KEY=" + key + "\n" if binding is existing[0]
                       else binding.original.string for binding in bindings)
    else:
        data = data.rstrip("\r\n") + "\nAPP_KEY=" + key + "\n"
    fd, temporary = tempfile.mkstemp(prefix=".env-key-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        current = path.lstat()
        if (not os.path.samestat(info, current) or current.st_nlink != 1 or
                (current.st_mtime_ns, current.st_size, current.st_ctime_ns) !=
                (info.st_mtime_ns, info.st_size, info.st_ctime_ns)):
            raise ValueError("Environment file changed")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
