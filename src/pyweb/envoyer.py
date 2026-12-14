"""Local POSIX release symlink switching with a bounded trusted release layout."""
from pathlib import Path
from contextlib import contextmanager
import os,re,secrets

def _name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",value):
        raise ValueError("Invalid release name")
    return value

class Releases:
    def __init__(self,root):
        self.root=Path(root).resolve(strict=True)
        self.releases=self.root/"releases"
        if self.releases.is_symlink() or not self.releases.is_dir():raise ValueError("Trusted releases directory required")
        self.current=self.root/"current"

    @contextmanager
    def _lock(self):
        import fcntl
        fd=os.open(self.root/".release.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX)
            yield
        finally:os.close(fd)

    def target(self,name):
        path=self.releases/_name(name)
        if path.is_symlink() or not path.is_dir():raise ValueError("Release unavailable")
        return path

    def active(self):
        if not self.current.is_symlink():
            if self.current.exists():raise ValueError("Current must be a release symlink")
            return None
        target=self.current.resolve(strict=True)
        if target.parent!=self.releases or target!=self.target(target.name):
            raise ValueError("Current points outside releases")
        return target.name

    def activate(self,name,*,check):
        if not callable(check):raise TypeError("Release check required")
        with self._lock():
            path=self.target(name)
            previous=self.active()
            if check(path) is not True:raise RuntimeError("Release check failed")
            if previous==name:return previous
            temp=self.root/(".current-"+secrets.token_hex(12))
            try:
                temp.symlink_to(Path("releases")/name,target_is_directory=True)
                os.replace(temp,self.current)
            finally:
                if temp.is_symlink():temp.unlink()
            return previous

    def rollback(self,name,*,check):
        return self.activate(name,check=check)
