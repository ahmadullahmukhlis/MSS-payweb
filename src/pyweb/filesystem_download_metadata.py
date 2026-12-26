from dataclasses import dataclass
from datetime import datetime,timezone
from email.utils import format_datetime
import re

@dataclass(frozen=True)
class DownloadMetadata:
    size:int
    modified:datetime
    digest:str
    def __post_init__(self):
        if type(self.size) is not int or self.size<0 or self.modified.utcoffset() is None or not isinstance(self.digest,str) or not re.fullmatch(r"[0-9a-f]{64}",self.digest):
            raise ValueError("Invalid download metadata")
    def headers(self):
        return {"Content-Length":str(self.size),"Last-Modified":format_datetime(self.modified.astimezone(timezone.utc),usegmt=True),"ETag":'"'+self.digest+'"'}
    def matches_etag(self,value):
        return value==self.headers()["ETag"]

    @classmethod
    def from_bytes(cls,data,modified):
        from hashlib import sha256
        if not isinstance(data,bytes): raise TypeError("Expected bytes")
        return cls(len(data),modified,sha256(data).hexdigest())

    @classmethod
    def from_file(cls,path,*,maximum=10485760):
        import os
        from .file_integrity import digest_stream_limited
        with open(path,"rb") as stream:
            before=os.fstat(stream.fileno())
            digest,size=digest_stream_limited(stream,maximum)
            after=os.fstat(stream.fileno())
            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns) or size!=after.st_size: raise ValueError("File changed during hashing")
            return cls(size,datetime.fromtimestamp(after.st_mtime,timezone.utc),digest)

    def as_dict(self):
        return {"size":self.size,"modified":self.modified.astimezone(timezone.utc).isoformat(),"digest":self.digest}

    @classmethod
    def from_dict(cls,row):
        if not isinstance(row,dict) or set(row)!={"size","modified","digest"} or not isinstance(row["modified"],str) or len(row["modified"])>64: raise ValueError("Invalid metadata")
        return cls(row["size"],datetime.fromisoformat(row["modified"]),row["digest"])

    def verify_bytes(self,data):
        from hmac import compare_digest
        if not isinstance(data,bytes): raise TypeError("Expected bytes")
        from hashlib import sha256
        return len(data)==self.size and compare_digest(sha256(data).hexdigest(),self.digest)

    def conditional_status(self,method,headers):
        from .http_conditional import conditional_status
        return conditional_status(method,headers,self.headers()["ETag"],self.modified)

    def response_headers(self,filename,*,inline=False):
        from .http_content_disposition import disposition_headers
        return {**self.headers(),**disposition_headers(filename,inline=inline)}

    def response(self,data,filename,*,method="GET",headers=None,media_type="application/octet-stream"):
        from starlette.responses import Response
        if method not in ("GET","HEAD") or not self.verify_bytes(data): raise ValueError("Invalid download")
        status=self.conditional_status(method,headers or {})
        output=self.response_headers(filename)
        if status!=200:
            del output["Content-Length"]
            return Response(status_code=status,headers=output)
        return Response(data if method=="GET" else b"",headers=output,media_type=media_type)

    def changed_since(self,other):
        if not isinstance(other,DownloadMetadata): raise TypeError("Expected metadata")
        return self.size!=other.size or self.digest!=other.digest or self.modified!=other.modified

    def verify_file(self,path,*,maximum=10485760):
        actual=self.from_file(path,maximum=maximum)
        return actual.size==self.size and actual.digest==self.digest

def download_private_headers(metadata,filename,*,inline=False):
    return {**metadata.response_headers(filename,inline=inline),"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"}

def download_read_snapshot(path,*,maximum=10485760):
    import os,stat
    if type(maximum) is not int or not 0<=maximum<=104857600:raise ValueError("Invalid budget")
    with open(path,"rb") as source:
        before=os.fstat(source.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>maximum:raise ValueError("Invalid file")
        data=source.read(maximum+1);after=os.fstat(source.fileno())
        if len(data)>maximum or len(data)!=after.st_size or (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):raise ValueError("File changed")
    return DownloadMetadata.from_bytes(data,datetime.fromtimestamp(after.st_mtime,timezone.utc)),data

def download_snapshot_verify(snapshot,expected):
    metadata,data=snapshot
    if not isinstance(expected,DownloadMetadata) or metadata.digest!=expected.digest or metadata.size!=expected.size or not expected.verify_bytes(data):raise ValueError("Download changed")
    return snapshot

def download_authorize(path,*,actor,authorize):
    from .orm_tools import sync_call
    from pathlib import Path
    path=Path(path)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,path) is not True:raise PermissionError("Download denied")
    return path

def download_private_response(snapshot,filename,*,method="GET",headers=None,media_type="application/octet-stream"):
    metadata,data=snapshot
    response=metadata.response(data,filename,method=method,headers=headers,media_type=media_type)
    response.headers["Cache-Control"]="private, no-store";response.headers["X-Content-Type-Options"]="nosniff"
    return response

def download_authorized_response(path,filename,*,actor,authorize,maximum=10485760,**options):
    path=download_authorize(path,actor=actor,authorize=authorize)
    return download_private_response(download_read_snapshot(path,maximum=maximum),filename,**options)

def download_confirmed_response(path,filename,expected,*,actor,authorize,maximum=10485760,**options):
    path=download_authorize(path,actor=actor,authorize=authorize)
    return download_private_response(download_snapshot_verify(download_read_snapshot(path,maximum=maximum),expected),filename,**options)

def download_manifest(paths,*,maximum=10485760,max_items=100):
    from itertools import islice
    if type(max_items) is not int or not 1<=max_items<=1000 or type(maximum) is not int or not 0<=maximum<=104857600:raise ValueError("Invalid inventory")
    rows=tuple(islice(paths,max_items+1))
    if len(rows)>max_items:raise ValueError("Too many files")
    if any(not isinstance(row,(list,tuple)) or len(row)!=2 or not isinstance(row[0],str) or not row[0] for row in rows):raise ValueError("Invalid entry")
    if len({row[0] for row in rows})!=len(rows):raise ValueError("Duplicate key")
    result={};remaining=maximum
    for key,path in rows:
        metadata,_=download_read_snapshot(path,maximum=remaining);remaining-=metadata.size;result[key]=metadata
    return result

def download_manifest_report(manifest):
    return {"files":len(manifest),"bytes":sum(v.size for v in manifest.values()),"documents":{k:v.as_dict() for k,v in manifest.items()}}

def download_manifest_changes(previous,current):
    return {"added":tuple(k for k in current if k not in previous),"removed":tuple(k for k in previous if k not in current),"changed":tuple(k for k in previous if k in current and previous[k].changed_since(current[k]))}
