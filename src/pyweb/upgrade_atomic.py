"""Atomic replacement for framework-managed files."""
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

def atomic_write(destination,content):
    destination=Path(destination)
    if destination.is_symlink():raise ValueError("Refusing symlinked upgrade destination")
    mode=None
    if destination.exists():
        info=destination.stat()
        if not stat.S_ISREG(info.st_mode):raise ValueError("Expected regular upgrade file")
        mode=stat.S_IMODE(info.st_mode)
    temp=None
    try:
        with NamedTemporaryFile(dir=destination.parent,delete=False) as stream:
            temp=Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if mode is not None:temp.chmod(mode)
        if destination.is_symlink():raise ValueError("Upgrade destination became a symlink")
        temp.replace(destination)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)
