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
