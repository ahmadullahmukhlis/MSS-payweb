import hashlib,json,os
from pathlib import Path
from .filesystem import Storage

class LocalStorage(Storage):
    def put_text(self,name,text,encoding='utf-8',*,max_bytes=None,overwrite=True):
        if not isinstance(text,str):raise TypeError("Expected text")
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes<0):raise ValueError("Invalid byte limit")
        self.put_stream(name,(text.encode(encoding),),max_bytes=max_bytes,overwrite=overwrite)
    def get_text(self,name,encoding='utf-8',*,max_bytes=None):
        data=self.get(name) if max_bytes is None else self.get_bounded(name,max_bytes=max_bytes)
        return data.decode(encoding)
    def put_json(self,name,value,*,max_bytes=None,overwrite=True):
        encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False)
        self.put_stream(name,(part.encode('utf-8') for part in encoder.iterencode(value)),max_bytes=max_bytes,overwrite=overwrite)
    def get_json(self,name,*,max_bytes=None):
        return json.loads(self.get_text(name,max_bytes=max_bytes))
    def checksum(self,name,algorithm='sha256'):
        if algorithm not in ('sha256','sha512'):raise ValueError('Unsupported digest')
        h=hashlib.new(algorithm)
        with self.open_read(name) as f:
            for chunk in iter(lambda:f.read(65536),b''):h.update(chunk)
        return h.hexdigest()
    def chunks(self,name,size=65536):
        if type(size) is not int or not 1<=size<=1048576:raise ValueError('Invalid chunk size')
        with self.open_read(name) as f:yield from iter(lambda:f.read(size),b'')
    def make_directory(self,name,*,parents=True):return super().make_directory(name,parents=parents)
    def remove_directory(self,name):self.path(name).rmdir()
    def directories(self,name=None,*,recursive=False):return super().directories(name,recursive=recursive)
    def size(self,name):return self.metadata(name)['size']
    def last_modified(self,name):return self.metadata(name)['modified_at']
    def copy_to(self,name,target,destination,*,max_bytes=None,overwrite=True):
        if not callable(getattr(target,'put_stream',None)):raise TypeError('Streaming disk required')
        if type(overwrite) is not bool:raise ValueError("Invalid overwrite policy")
        return target.put_stream(destination,self.chunks(name),max_bytes=max_bytes,overwrite=overwrite)

def storage_digest_record(disk,name,*,maximum=10485760):
    if type(maximum) is not int or not 1<=maximum<=1073741824: raise ValueError("Invalid byte budget")
    h=hashlib.sha256();total=0
    for chunk in disk.chunks(name):
        total+=len(chunk)
        if total>maximum: raise ValueError("Storage byte budget exceeded")
        h.update(chunk)
    return {"size":total,"sha256":h.hexdigest()}

def storage_require_digest(disk,name,expected,**options):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",expected): raise ValueError("Invalid digest")
    row=storage_digest_record(disk,name,**options)
    if not hmac.compare_digest(row["sha256"],expected.lower()): raise ValueError("Digest mismatch")
    return row

def storage_put_verified(disk,name,chunks,*,expected,maximum=10485760,overwrite=False):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",expected) or type(maximum) is not int or not 1<=maximum<=1073741824: raise ValueError("Invalid publication policy")
    def verified():
        digest=hashlib.sha256();total=0
        for chunk in chunks:
            if not isinstance(chunk,(bytes,bytearray,memoryview)): raise TypeError("Expected bytes")
            chunk=bytes(chunk);total+=len(chunk)
            if total>maximum: raise ValueError("Byte budget exceeded")
            digest.update(chunk);yield chunk
        if not hmac.compare_digest(digest.hexdigest(),expected.lower()): raise ValueError("Digest mismatch")
    return disk.put_stream(name,verified(),max_bytes=maximum,overwrite=overwrite)

def storage_copy_verified(source,name,target,destination,*,maximum=10485760,overwrite=False):
    row=storage_digest_record(source,name,maximum=maximum)
    return storage_put_verified(target,destination,source.chunks(name),expected=row["sha256"],maximum=maximum,overwrite=overwrite)

def storage_json_strict(disk,name,*,maximum=1048576):
    def pairs(rows):
        result=dict(rows)
        if len(result)!=len(rows): raise ValueError("Duplicate JSON key")
        return result
    def invalid(value): raise ValueError("Invalid JSON constant")
    return json.loads(disk.get_bounded(name,max_bytes=maximum).decode("utf-8"),object_pairs_hook=pairs,parse_constant=invalid)

def storage_json_canonical(disk,name,value,*,maximum=1048576,overwrite=False):
    data=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
    return disk.put_stream(name,[data],max_bytes=maximum,overwrite=overwrite)

def storage_line_iter(disk,name,*,max_line_bytes=65536,max_lines=10000):
    if type(max_line_bytes) is not int or not 1<=max_line_bytes<=1048576 or type(max_lines) is not int or not 1<=max_lines<=100000: raise ValueError("Invalid line limits")
    with disk.open_read(name) as stream:
        for index in range(max_lines+1):
            line=stream.readline(max_line_bytes+1)
            if not line: return
            if index==max_lines or len(line)>max_line_bytes: raise ValueError("Line budget exceeded")
            yield line.decode("utf-8")

def storage_jsonl_iter(disk,name,**limits):
    for line in storage_line_iter(disk,name,**limits):
        if line.strip():
            def invalid(value): raise ValueError("Invalid JSON constant")
            yield json.loads(line,parse_constant=invalid)

def storage_put_jsonl(disk,name,rows,*,maximum=1048576,max_rows=10000,overwrite=False):
    if type(max_rows) is not int or not 1<=max_rows<=100000: raise ValueError("Invalid row budget")
    def chunks():
        for i,row in enumerate(rows):
            if i>=max_rows: raise ValueError("Row limit exceeded")
            yield (json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode("utf-8")
    return disk.put_stream(name,chunks(),max_bytes=maximum,overwrite=overwrite)

def storage_verify_manifest(disk,manifest,*,maximum=10485760):
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=1000 or type(maximum) is not int or not 1<=maximum<=1073741824: raise ValueError("Invalid manifest")
    total=0;result={}
    for name,digest in manifest.items():
        row=storage_require_digest(disk,name,digest,maximum=max(1,maximum-total))
        total+=row["size"]
        if total>maximum: raise ValueError("Manifest exceeds byte budget")
        result[name]=row
    return result
