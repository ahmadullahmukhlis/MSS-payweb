"""Immutable, disk-staged content-addressed objects."""
import hashlib
import hmac
from contextlib import contextmanager
from tempfile import TemporaryFile
from .storage_content_addressed import ContentStore
from .storage_atomic_copy_budget import checked_chunks
from .orm_tools import sync_call

class StreamingContentStore:
    """The disk must support atomic no-overwrite put_stream and open_read.

    Objects are immutable by convention; a trusted storage root is required.
    Temporary files are private and closed on every exit.
    """
    def __init__(self,disk,*,prefix="objects",max_bytes=1073741824,directory=None,max_chunks=1000000):
        if not all(callable(getattr(disk,n,None)) for n in ("put_stream","open_read")):
            raise TypeError("Streaming disk required")
        if type(max_chunks) is not int or not 1<=max_chunks<=1000000:raise ValueError("Invalid chunk budget")
        self.disk=disk
        self.paths=ContentStore(lambda *a:None,lambda *a:None,prefix=prefix,max_bytes=max_bytes)
        self.max_bytes=max_bytes;self.directory=directory;self.max_chunks=max_chunks

    def path(self,digest):return self.paths.path(digest)

    @contextmanager
    def _stage(self,chunks,*,expected=None,size=None):
        if expected is not None:self.path(expected)
        if size is not None and (type(size) is not int or not 0<=size<=self.max_bytes):
            raise ValueError("Invalid expected size")
        digest=hashlib.sha256();total=0
        with TemporaryFile(mode="w+b",dir=self.directory) as stream:
            iterator=iter(chunks)
            try:
                for count,chunk in enumerate(iterator,1):
                    if count>self.max_chunks:raise ValueError("Chunk budget exceeded")
                    if type(chunk) is not bytes:raise TypeError("Expected bytes")
                    total+=len(chunk)
                    if total>self.max_bytes or size is not None and total>size:raise ValueError("Content exceeds budget")
                    digest.update(chunk)
                    if stream.write(chunk)!=len(chunk):raise OSError("Incomplete staging write")
            finally:
                close=getattr(iterator,"close",None)
                if callable(close):close()
            actual=digest.hexdigest()
            if size is not None and total!=size:raise ValueError("Content length mismatch")
            if expected is not None and not hmac.compare_digest(actual,expected):raise ValueError("Content digest mismatch")
            stream.seek(0)
            yield stream,{"digest":actual,"bytes":total,"path":self.path(actual)}

    def put(self,chunks,*,expected=None,size=None):
        with self._stage(chunks,expected=expected,size=size) as (stream,meta):
            try:
                self.disk.put_stream(meta["path"],checked_chunks(stream,max_bytes=meta["bytes"]),
                                     max_bytes=meta["bytes"],overwrite=False)
            except FileExistsError:
                # Reuse only after verifying the already published object.
                self.verify(meta["digest"],size=meta["bytes"])
                return {**meta,"created":False}
            return {**meta,"created":True}

    @contextmanager
    def open_verified(self,digest,*,size=None):
        path=self.path(digest)
        with self.disk.open_read(path) as source:
            with self._stage(checked_chunks(source,max_bytes=self.max_bytes),expected=digest,size=size) as result:
                yield result

    def verify(self,digest,*,size=None):
        with self.open_verified(digest,size=size) as (_,meta):return meta

    def copy_to(self,digest,target,*,size=None):
        if not isinstance(target,StreamingContentStore):raise TypeError("Expected content store")
        with self.open_verified(digest,size=size) as (stream,meta):
            return target.put(checked_chunks(stream,max_bytes=meta["bytes"]),expected=digest,size=meta["bytes"])

    def put_authorized(self,chunks,*,actor,authorize,expected,size=None):
        self.path(expected)
        if actor is None or not callable(authorize) or sync_call(authorize,actor,"write",expected) is not True:
            raise PermissionError("Content write denied")
        return self.put(chunks,expected=expected,size=size)

    @contextmanager
    def read_authorized(self,digest,*,actor,authorize,size=None):
        self.path(digest)
        if actor is None or not callable(authorize) or sync_call(authorize,actor,"read",digest) is not True:
            raise PermissionError("Content read denied")
        with self.open_verified(digest,size=size) as result:yield result
