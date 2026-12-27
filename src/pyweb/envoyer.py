"""Local POSIX release symlink switching with a bounded trusted release layout."""
from pathlib import Path
from contextlib import contextmanager
import os,re,secrets
from .orm_tools import sync_call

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
            if sync_call(check,path) is not True:raise RuntimeError("Release check failed")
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

    def names(self):
        names=[]
        for index,p in enumerate(self.releases.iterdir()):
            if index>=10000:raise ValueError('Release inventory budget exceeded')
            if not p.is_symlink() and p.is_dir() and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',p.name):names.append(p.name)
        return tuple(sorted(names))

    def has_release(self,name):
        try:self.target(name)
        except ValueError:return False
        return True

    def inactive_releases(self):
        active=self.active()
        return tuple(name for name in self.names() if name!=active)

    def release_report(self):
        active=self.active()
        return tuple({'name':name,'active':name==active} for name in self.names())

    def require_active(self):
        name=self.active()
        if name is None:raise RuntimeError('No active release')
        return name

    def check_release(self,name,check):
        if not callable(check):raise TypeError('Release check required')
        return sync_call(check,self.target(name)) is True

    def check_inventory(self,check):
        if not callable(check):raise TypeError('Release check required')
        return {name:self.check_release(name,check) for name in self.names()}

    def activation_plan(self,name):
        self.target(name)
        return {'previous':self.active(),'target':name}

    def activate_if_current(self,name,*,expected,check):
        if not callable(check):raise TypeError('Release check required')
        with self._lock():
            previous=self.active()
            if previous!=expected:raise RuntimeError('Active release changed')
            target=self.target(name)
            if sync_call(check,target) is not True:raise RuntimeError('Release check failed')
            if previous!=name:
                from .envoyer_health import _switch
                _switch(self,name)
            return previous

    def rollback_candidates(self,check):
        if not callable(check):raise TypeError('Release check required')
        return tuple(name for name in self.inactive_releases() if self.check_release(name,check))
