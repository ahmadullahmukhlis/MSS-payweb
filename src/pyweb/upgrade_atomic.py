"""Atomic replacement for framework-managed files."""
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile


def _redirected(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400))


def _destination_info(path):
    try:info=path.lstat()
    except FileNotFoundError:return None
    if _redirected(info):raise ValueError("Refusing symlinked or redirected upgrade destination")
    if not stat.S_ISREG(info.st_mode):raise ValueError("Expected regular upgrade file")
    if info.st_nlink!=1:raise ValueError("Refusing hard-linked upgrade destination")
    return info


def _directory_info(path):
    info=path.lstat()
    if _redirected(info) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("Invalid or redirected upgrade parent directory")
    return info


def atomic_write(destination,content):
    destination=Path(destination)
    if not isinstance(content,bytes):raise ValueError("Upgrade content must be bytes")
    parent=destination.parent
    parent_info=_directory_info(parent)
    original=_destination_info(destination)
    temp=None
    try:
        with NamedTemporaryFile(dir=parent,delete=False) as stream:
            temp=Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if original is not None:temp.chmod(stat.S_IMODE(original.st_mode))
        if not os.path.samestat(parent_info,_directory_info(parent)):
            raise ValueError("Upgrade parent directory identity changed")
        current=_destination_info(destination)
        if (original is None)!=(current is None) or (original is not None and (
            not os.path.samestat(original,current) or
            (original.st_size,original.st_mtime_ns,original.st_ctime_ns,original.st_mode)!=
            (current.st_size,current.st_mtime_ns,current.st_ctime_ns,current.st_mode)
        )):
            raise ValueError("Upgrade destination changed during atomic write")
        temp.replace(destination)
    finally:
        if temp is not None and os.path.samestat(parent_info,_directory_info(parent)):
            temp.unlink(missing_ok=True)
