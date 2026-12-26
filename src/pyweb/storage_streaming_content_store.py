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
    def _stage(self,chunks,*,expected=None,size=None,trusted=False):
        if expected is not None:self.path(expected)
        if size is not None and (type(size) is not int or not 0<=size<=self.max_bytes):
            raise ValueError("Invalid expected size")
        digest=hashlib.sha256();total=0
        with TemporaryFile(mode="w+b",dir=self.directory) as stream:
            iterator=iter(chunks)
            try:
                for count,chunk in enumerate(iterator,1):
                    if not trusted and count>self.max_chunks:raise ValueError("Chunk budget exceeded")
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
            return self._publish(stream,meta)

    def _publish(self,stream,meta):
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
            with self._stage(checked_chunks(source,max_bytes=self.max_bytes),expected=digest,size=size,trusted=True) as result:
                yield result

    def verify(self,digest,*,size=None):
        with self.open_verified(digest,size=size) as (_,meta):return meta

    def copy_to(self,digest,target,*,size=None):
        if not isinstance(target,StreamingContentStore):raise TypeError("Expected content store")
        with self.open_verified(digest,size=size) as (stream,meta):
            if meta["bytes"]>target.max_bytes:raise ValueError("Content exceeds target budget")
            return target._publish(stream,{**meta,"path":target.path(digest)})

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

    def manifest_validate(self,manifest,*,max_total=1073741824):
        return self.paths.manifest_validate(manifest,max_total=max_total)

    def exists(self,digest,*,size=None):
        """Missing only; a corrupt or inaccessible object is an error."""
        try:self.verify(digest,size=size)
        except FileNotFoundError:return False
        return True

    def manifest_report(self,manifest,*,max_total=1073741824):
        rows=self.manifest_validate(manifest,max_total=max_total)
        missing=tuple(k for k,v in rows.items() if not self.exists(k,size=v))
        return {"objects":len(rows),"bytes":sum(rows.values()),"missing":missing,
                "missing_bytes":sum(rows[k] for k in missing)}

    def manifest_require_complete(self,manifest,*,max_total=1073741824):
        report=self.manifest_report(manifest,max_total=max_total)
        if report["missing"]:raise FileNotFoundError("Manifest incomplete")
        return report

    def manifest_copy(self,manifest,target,*,max_total=1073741824):
        """Preflight both manifests. Copy each object atomically, not the batch."""
        if not isinstance(target,StreamingContentStore):raise TypeError("Expected content store")
        rows=self.manifest_validate(manifest,max_total=max_total)
        target.manifest_validate(rows,max_total=max_total)
        self.manifest_require_complete(rows,max_total=max_total)
        return {k:self.copy_to(k,target,size=v) for k,v in rows.items()}

    def manifest_copy_authorized(self,manifest,target,*,actor,authorize,max_total=1073741824):
        rows=self.manifest_validate(manifest,max_total=max_total)
        if actor is None or not callable(authorize):raise PermissionError("Transfer denied")
        for digest in rows:
            for action in ("read","write"):
                if sync_call(authorize,actor,action,digest) is not True:raise PermissionError("Transfer denied")
        return self.manifest_copy(rows,target,max_total=max_total)

    @contextmanager
    def chunks_verified(self,digest,*,size=None,chunk_size=65536):
        if type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid chunk size")
        with self.open_verified(digest,size=size) as (stream,meta):
            chunks=checked_chunks(stream,max_bytes=meta["bytes"],chunk_size=chunk_size)
            try:yield chunks,meta
            finally:chunks.close()
