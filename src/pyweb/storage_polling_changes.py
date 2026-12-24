"""Metadata-based polling for application-controlled local Storage roots.

This is not an audit/security monitor: intermediate changes and same-metadata
writes can be missed. A rename is reported as removal plus creation.
"""
import asyncio
import math
import os
import stat
from dataclasses import dataclass
from types import MappingProxyType
from threading import Lock
from contextlib import contextmanager
from .filesystem import Storage


@dataclass(frozen=True)
class FileVersion:
    size: int
    modified_ns: int
    changed_ns: int
    device: int
    inode: int


@dataclass(frozen=True)
class FileChange:
    name: str
    kind: str
    before: FileVersion | None
    after: FileVersion | None


class StorageChanges:
    def __init__(self,storage,*,directory=None,max_entries=10000,max_depth=16):
        if not isinstance(storage,Storage):
            raise TypeError("Expected local Storage")
        if (type(max_entries) is not int or not 1<=max_entries<=100000
                or type(max_depth) is not int or not 0<=max_depth<=64):
            raise ValueError("Invalid scan budget")
        self.storage,self.directory=storage,directory
        self.max_entries,self.max_depth=max_entries,max_depth
        self._previous=None
        self._owner=Lock()
        self._revision=0

    def snapshot(self):
        root=self.storage.root if self.directory is None else self.storage.path(self.directory)
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Expected existing scan directory")
        todo=[(root,0)]
        visited=0
        result={}
        while todo:
            directory,depth=todo.pop()
            with os.scandir(directory) as entries:
                for entry in entries:
                    visited+=1
                    if visited>self.max_entries:
                        raise ValueError("Storage scan entry budget exceeded")
                    if entry.name.startswith(".pyweb-upload-") or entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if depth>=self.max_depth:
                            raise ValueError("Storage scan depth exceeded")
                        todo.append((entry.path,depth+1))
                        continue
                    info=entry.stat(follow_symlinks=False)
                    if not stat.S_ISREG(info.st_mode):
                        continue
                    from pathlib import Path
                    name=Path(entry.path).relative_to(self.storage.root).as_posix()
                    self.storage.path(name)
                    result[name]=FileVersion(info.st_size,info.st_mtime_ns,info.st_ctime_ns,
                                             info.st_dev,info.st_ino)
        return MappingProxyType(dict(sorted(result.items())))

    @contextmanager
    def _ownership(self):
        if not self._owner.acquire(blocking=False):
            raise RuntimeError("Storage observer already active")
        try:
            yield
        finally:
            self._owner.release()

    @staticmethod
    def _diff(previous,current):
        if previous is None:
            return ()
        return tuple(FileChange(name,
            "created" if name not in previous else "removed" if name not in current else "modified",
            previous.get(name),current.get(name))
            for name in sorted(previous.keys()|current.keys())
            if previous.get(name)!=current.get(name))

    def _accept(self,current):
        changes=self._diff(self._previous,current)
        self._previous=current
        self._revision+=1
        return changes

    def baseline(self):
        """Return a read-only accepted snapshot, or None before priming."""
        with self._ownership():
            return self._previous

    def reset(self):
        """Forget the accepted snapshot without reading storage."""
        with self._ownership():
            self._previous=None
            self._revision+=1

    def status(self):
        with self._ownership():
            return {"primed":self._previous is not None,
                    "entries":len(self._previous) if self._previous is not None else 0,
                    "revision":self._revision}

    def preview(self):
        """Inspect changes without advancing the accepted baseline."""
        with self._ownership():
            return self._diff(self._previous,self.snapshot())

    def poll(self):
        """Prime silently on first scan; failed scans retain the last baseline."""
        with self._ownership():
            return self._accept(self.snapshot())

    async def watch(self,*,interval=1,max_polls=1000):
        if (type(interval) not in (int,float) or not math.isfinite(interval)
                or not .01<=interval<=3600 or type(max_polls) is not int
                or not 1<=max_polls<=100000):
            raise ValueError("Invalid polling policy")
        # One consumer owns baseline mutations until its iterator closes.
        # The worker only reads; cancellation cannot commit a late snapshot.
        with self._ownership():
            for index in range(max_polls):
                if index:
                    await asyncio.sleep(interval)
                current=await asyncio.to_thread(self.snapshot)
                changes=self._accept(current)
                if changes:
                    yield changes
