"""Serialize cooperating framework upgrade processes on POSIX and Windows."""
import os
import stat
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from contextvars import ContextVar
import asyncio
import threading

_held=ContextVar("pyweb_upgrade_locks",default=())


def _owner():
    try:task=asyncio.current_task()
    except RuntimeError:task=None
    return os.getpid(),threading.current_thread(),task

def _reparse(info):
    return bool(getattr(info,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400))


def _check_directory(directory):
    info=directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or _reparse(info):
        raise ValueError("Invalid or redirected upgrade metadata directory")
    return info


def _regular_path(path):
    try:info=path.lstat()
    except FileNotFoundError:return
    if _reparse(info):raise ValueError("Refusing redirected upgrade metadata file")
    if not stat.S_ISREG(info.st_mode):raise ValueError("Invalid upgrade lock file type")
    if info.st_nlink!=1:raise ValueError("Refusing hard-linked upgrade lock")


def _check_identity(path,fd):
    info=os.fstat(fd)
    current=path.lstat()
    if _reparse(current) or _reparse(info):raise ValueError("Refusing redirected upgrade metadata file")
    if not stat.S_ISREG(current.st_mode) or not stat.S_ISREG(info.st_mode):
        raise ValueError("Invalid upgrade lock file type")
    if info.st_nlink!=1 or current.st_nlink!=1 or not os.path.samestat(info,current):
        raise ValueError("Upgrade lock file identity changed")


def _ignore_lock(directory):
    """Preserve project ignore rules and append a narrowly scoped runtime rule."""
    _ensure_ignore_rules(directory,(b"/upgrade.lock",))


def _ensure_ignore_rules(directory,rules):
    _check_directory(directory)
    ignore=directory/".gitignore"
    if ignore.is_symlink():raise ValueError("Refusing symlinked upgrade ignore file")
    if ignore.exists() and not ignore.is_file():raise ValueError("Invalid upgrade ignore file")
    _regular_path(ignore)
    flags=os.O_RDWR|os.O_CREAT|os.O_APPEND|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
    fd=os.open(ignore,flags,0o600)
    with os.fdopen(fd,"a+b") as stream:
        _check_identity(ignore,stream.fileno())
        limit=1024*1024
        if os.fstat(stream.fileno()).st_size>limit:raise ValueError("Upgrade ignore file exceeds size limit")
        stream.seek(0)
        existing=stream.read(limit+1)
        if len(existing)>limit:raise ValueError("Upgrade ignore file exceeds size limit")
        if tuple(existing.splitlines()[-len(rules):])==rules:return
        suffix=(b"\n" if existing and not existing.endswith(b"\n") else b"")+b"\n".join(rules)+b"\n"
        if len(existing)+len(suffix)>limit:raise ValueError("Upgrade ignore file exceeds size limit")
        _check_identity(ignore,stream.fileno())
        stream.write(suffix)
        stream.flush()
        os.fsync(stream.fileno())


@contextmanager
def upgrade_lock(root):
    root=Path(root).resolve(strict=True)
    owner=_owner()
    if any(entry[0]==root and entry[1]==owner and entry[2][0] for entry in _held.get()):
        yield
        return
    directory=root/".mss"
    if directory.is_symlink():raise ValueError("Refusing symlinked upgrade lock directory")
    directory.mkdir(mode=0o700,exist_ok=True)
    directory_info=_check_directory(directory)
    path=directory/"upgrade.lock"
    if path.is_symlink():raise ValueError("Refusing symlinked upgrade lock")
    _regular_path(path)
    fd=os.open(path,os.O_RDWR|os.O_CREAT|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0),0o600)
    acquired=False
    token=None
    active=[False]
    try:
        _check_identity(path,fd)
        try:
            if os.name=="nt":
                import msvcrt
                if os.fstat(fd).st_size==0:os.write(fd,b"0")
                os.lseek(fd,0,os.SEEK_SET)
                msvcrt.locking(fd,msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Another upgrade or backup operation is active; retry when finished") from error
        acquired=True
        if not os.path.samestat(directory_info,_check_directory(directory)):raise ValueError("Upgrade metadata directory identity changed")
        _check_identity(path,fd)
        _ignore_lock(directory)
        if not os.path.samestat(directory_info,_check_directory(directory)):raise ValueError("Upgrade metadata directory identity changed")
        _check_identity(path,fd)
        active[0]=True
        token=_held.set((*_held.get(),(root,owner,active)))
        yield
    finally:
        active[0]=False
        if token is not None:_held.reset(token)
        try:
            if acquired:
                if os.name=="nt":
                    import msvcrt
                    os.lseek(fd,0,os.SEEK_SET)
                    msvcrt.locking(fd,msvcrt.LK_UNLCK,1)
                else:
                    import fcntl
                    fcntl.flock(fd,fcntl.LOCK_UN)
        finally:os.close(fd)

def serialize_apply(function):
    """Preview operations remain read-only; mutations acquire a project lock."""
    @wraps(function)
    def wrapped(root,*args,**kwargs):
        if not kwargs.get("apply",False):return function(root,*args,**kwargs)
        with upgrade_lock(root):
            return function(root,*args,**kwargs)
    return wrapped
