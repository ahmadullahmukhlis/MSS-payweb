from pathlib import Path
from threading import RLock
from tempfile import TemporaryDirectory
import hashlib,hmac,re,secrets,time,math

def _owner(owner):
    if not isinstance(owner,str) or not 1<=len(owner)<=160:raise ValueError('Invalid upload owner')
    return owner

def _digest(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9a-f]{64}',value):raise ValueError('Invalid SHA-256 digest')
    return value

class ResumableUploads:
    def __init__(self,*,max_sessions=100,max_total=1073741824,max_chunk=1048576,clock=time.monotonic,max_owner_sessions=None,max_owner_bytes=None):
        if any(type(v) is not int for v in (max_sessions,max_total,max_chunk)) or not 1<=max_sessions<=1000 or not 1<=max_total<=10737418240 or not 1<=max_chunk<=16777216 or not callable(clock):raise ValueError('Invalid upload capacity')
        max_owner_sessions=max_sessions if max_owner_sessions is None else max_owner_sessions
        max_owner_bytes=max_total if max_owner_bytes is None else max_owner_bytes
        if type(max_owner_sessions) is not int or not 1<=max_owner_sessions<=max_sessions or type(max_owner_bytes) is not int or not 0<=max_owner_bytes<=max_total:
            raise ValueError("Invalid owner quota")
        self.max_owner_sessions=max_owner_sessions;self.max_owner_bytes=max_owner_bytes;self._last=None
        self._temp=TemporaryDirectory(prefix='pyweb-upload-');self._root=Path(self._temp.name);self._rows={};self._lock=RLock();self._closed=False;self.max_sessions=max_sessions;self.max_total=max_total;self.max_chunk=max_chunk;self.clock=clock

    def _now(self):
        now=self.clock()
        if type(now) not in (int,float) or not math.isfinite(now) or self._last is not None and now<self._last:
            raise ValueError("Invalid staging clock")
        self._last=now
        return now

    def _row(self,owner,identity):
        _owner(owner)
        if self._closed:raise RuntimeError('Upload manager closed')
        row=self._rows.get(identity)
        if row is None or row['owner']!=owner or row['expires']<=self._now():raise LookupError('Upload unavailable')
        return row

    def start(self,owner,size,expected,*,ttl=3600,quota_owner=None):
        _owner(owner);_digest(expected)
        quota_owner=owner if quota_owner is None else _owner(quota_owner)
        if type(size) is not int or not 0<=size<=self.max_total or type(ttl) is not int or not 1<=ttl<=86400:raise ValueError('Invalid upload size or TTL')
        with self._lock:
            if self._closed:raise RuntimeError('Upload manager closed')
            self.prune()
            if len(self._rows)>=self.max_sessions or sum(v['size'] for v in self._rows.values())+size>self.max_total:raise OverflowError('Upload capacity exhausted')
            owned=[v for v in self._rows.values() if v["quota_owner"]==quota_owner]
            if len(owned)>=self.max_owner_sessions or sum(v["size"] for v in owned)+size>self.max_owner_bytes:
                raise OverflowError("Owner upload capacity exhausted")
            expires=self._now()+ttl
            if not math.isfinite(expires) or expires<=self._last:raise ValueError("Invalid expiry")
            identity=secrets.token_hex(16);path=self._root/identity
            with path.open('xb'):pass
            self._rows[identity]={'owner':owner,'quota_owner':quota_owner,'size':size,'offset':0,'expected':expected,'expires':expires,'path':path}
            return identity

    def append(self,owner,identity,offset,data,*,sha256=None):
        if type(offset) is not int or type(data) is not bytes or not 1<=len(data)<=self.max_chunk:raise ValueError('Invalid chunk')
        if sha256 is not None and not hmac.compare_digest(_digest(sha256),hashlib.sha256(data).hexdigest()):raise ValueError('Chunk digest mismatch')
        with self._lock:
            row=self._row(owner,identity)
            if offset!=row['offset'] or offset+len(data)>row['size']:raise ValueError('Upload offset mismatch')
            with row['path'].open('r+b') as stream:
                stream.seek(0,2)
                if stream.tell()!=offset:raise IOError('Staged upload changed')
                try:
                    if stream.write(data)!=len(data):raise IOError('Incomplete chunk write')
                    stream.flush()
                except BaseException:stream.truncate(offset);raise
            row['offset']+=len(data);return row['offset']

    def append_replay(self,owner,identity,offset,data,*,sha256):
        """Retry a previously written byte range without duplicating it.

        A retry must supply the identical bytes and a valid chunk digest.
        Partial overlap with new bytes is rejected, never appended.
        """
        if type(offset) is not int or offset<0 or type(data) is not bytes or not 1<=len(data)<=self.max_chunk:
            raise ValueError("Invalid chunk")
        if not hmac.compare_digest(_digest(sha256),hashlib.sha256(data).hexdigest()):
            raise ValueError("Chunk digest mismatch")
        with self._lock:
            row=self._row(owner,identity)
            if offset==row["offset"]:
                return {"offset":self.append(owner,identity,offset,data,sha256=sha256),"replayed":False}
            if offset>row["offset"] or offset+len(data)>row["offset"]:raise ValueError("Upload offset mismatch")
            with row["path"].open("rb") as stream:
                stream.seek(0,2)
                if stream.tell()!=row["offset"]:raise IOError("Staged upload changed")
                stream.seek(offset)
                if not hmac.compare_digest(stream.read(len(data)),data):raise ValueError("Chunk replay mismatch")
            return {"offset":row["offset"],"replayed":True}

    def owner_capacity(self,owner):
        _owner(owner)
        with self._lock:
            self.prune()
            rows=[v for v in self._rows.values() if v["quota_owner"]==owner]
            return {"sessions_remaining":self.max_owner_sessions-len(rows),
                    "bytes_remaining":self.max_owner_bytes-sum(v["size"] for v in rows)}

    def progress(self,owner,identity):
        with self._lock:
            row=self._row(owner,identity)
            return {"size":row["size"],"offset":row["offset"],"remaining":row["size"]-row["offset"],
                    "complete":row["offset"]==row["size"],"expires":row["expires"]}

    def status(self,owner,identity):
        with self._lock:
            row=self._row(owner,identity);return {k:row[k] for k in ('size','offset','expires')}

    def complete(self,owner,identity,disk,name,*,overwrite=False):
        from .storage_workflows import storage_put_verified
        if type(overwrite) is not bool:raise ValueError('Invalid overwrite policy')
        with self._lock:
            row=self._row(owner,identity)
            if row['offset']!=row['size']:raise ValueError('Upload incomplete')
            digest=hashlib.sha256()
            with row['path'].open('rb') as stream:
                for chunk in iter(lambda:stream.read(65536),b''):digest.update(chunk)
            if not hmac.compare_digest(digest.hexdigest(),row['expected']):raise ValueError('Upload digest mismatch')
            def chunks():
                with row['path'].open('rb') as stream:yield from iter(lambda:stream.read(65536),b'')
            if row['size']==0:disk.put_stream(name,(),max_bytes=0,overwrite=overwrite)
            else:storage_put_verified(disk,name,chunks(),expected=row['expected'],maximum=row['size'],overwrite=overwrite)
            row['path'].unlink();del self._rows[identity]
            return {'bytes':row['size'],'sha256':row['expected']}

    def abort(self,owner,identity):
        with self._lock:
            row=self._row(owner,identity);row['path'].unlink(missing_ok=True);del self._rows[identity]
            return True

    def prune(self):
        with self._lock:
            if self._closed:raise RuntimeError('Upload manager closed')
            now=self._now();ids=[k for k,v in self._rows.items() if v['expires']<=now]
            for identity in ids:self._rows[identity]['path'].unlink(missing_ok=True);del self._rows[identity]
            return len(ids)

    def active_for(self,owner):
        _owner(owner)
        with self._lock:
            self.prune();return tuple(k for k,v in self._rows.items() if v['owner']==owner)

    def capacity(self):
        with self._lock:
            self.prune();return {'sessions_remaining':self.max_sessions-len(self._rows),'bytes_remaining':self.max_total-sum(v['size'] for v in self._rows.values())}

    def close(self):
        with self._lock:
            if not self._closed:self._temp.cleanup();self._rows.clear();self._closed=True

    def quota_usage(self,quota_owner):
        """Aggregate reservations for a trusted quota identity, never session IDs."""
        _owner(quota_owner)
        with self._lock:
            self.prune()
            rows=[v for v in self._rows.values() if v["quota_owner"]==quota_owner]
            reserved=sum(v["size"] for v in rows)
            return {"sessions":len(rows),"reserved_bytes":reserved,
                    "uploaded_bytes":sum(v["offset"] for v in rows),
                    "completed_sessions":sum(v["offset"]==v["size"] for v in rows),
                    "sessions_remaining":self.max_owner_sessions-len(rows),
                    "bytes_remaining":self.max_owner_bytes-reserved}

    def scoped_inventory(self,owner):
        """Metadata for a single session-access scope, not a quota principal."""
        _owner(owner)
        with self._lock:
            self.prune()
            return tuple({"id":identity,"size":row["size"],"offset":row["offset"],
                          "remaining":row["size"]-row["offset"],
                          "complete":row["offset"]==row["size"]}
                         for identity,row in self._rows.items() if row["owner"]==owner)
