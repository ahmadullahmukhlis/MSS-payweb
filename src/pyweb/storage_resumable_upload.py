from pathlib import Path
from threading import RLock
from tempfile import TemporaryDirectory
import hashlib,hmac,re,secrets,time

def _owner(owner):
    if not isinstance(owner,str) or not 1<=len(owner)<=160:raise ValueError('Invalid upload owner')
    return owner

def _digest(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9a-f]{64}',value):raise ValueError('Invalid SHA-256 digest')
    return value

class ResumableUploads:
    def __init__(self,*,max_sessions=100,max_total=1073741824,max_chunk=1048576,clock=time.monotonic):
        if any(type(v) is not int for v in (max_sessions,max_total,max_chunk)) or not 1<=max_sessions<=1000 or not 1<=max_total<=10737418240 or not 1<=max_chunk<=16777216 or not callable(clock):raise ValueError('Invalid upload capacity')
        self._temp=TemporaryDirectory(prefix='pyweb-upload-');self._root=Path(self._temp.name);self._rows={};self._lock=RLock();self._closed=False;self.max_sessions=max_sessions;self.max_total=max_total;self.max_chunk=max_chunk;self.clock=clock

    def _row(self,owner,identity):
        _owner(owner)
        if self._closed:raise RuntimeError('Upload manager closed')
        row=self._rows.get(identity)
        if row is None or row['owner']!=owner or row['expires']<=self.clock():raise LookupError('Upload unavailable')
        return row

    def start(self,owner,size,expected,*,ttl=3600):
        _owner(owner);_digest(expected)
        if type(size) is not int or not 0<=size<=self.max_total or type(ttl) is not int or not 1<=ttl<=86400:raise ValueError('Invalid upload size or TTL')
        with self._lock:
            if self._closed:raise RuntimeError('Upload manager closed')
            self.prune()
            if len(self._rows)>=self.max_sessions or sum(v['size'] for v in self._rows.values())+size>self.max_total:raise OverflowError('Upload capacity exhausted')
            identity=secrets.token_hex(16);path=self._root/identity
            with path.open('xb'):pass
            self._rows[identity]={'owner':owner,'size':size,'offset':0,'expected':expected,'expires':self.clock()+ttl,'path':path}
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
                try:stream.write(data);stream.flush()
                except BaseException:stream.truncate(offset);raise
            row['offset']+=len(data);return row['offset']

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
            now=self.clock();ids=[k for k,v in self._rows.items() if v['expires']<=now]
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
