import hashlib
import hmac
import re

class ContentStore:
    def __init__(self,write,read,*,prefix="objects",max_bytes=10485760):
        if not callable(write) or not callable(read) or not isinstance(prefix,str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}",prefix) or type(max_bytes) is not int or not 1<=max_bytes<=2**31-1:raise ValueError("Invalid store")
        self.write,self.read,self.prefix,self.max_bytes=write,read,prefix,max_bytes
    def path(self,digest):
        if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):raise ValueError("Invalid digest")
        return f"{self.prefix}/{digest[:2]}/{digest}"
    def _digest(self,data):
        if not isinstance(data,bytes) or len(data)>self.max_bytes:raise ValueError("Invalid content")
        return hashlib.sha256(data).hexdigest()
    def put(self,data):
        digest=self._digest(data)
        self.write(self.path(digest),data)
        return digest
    def put_verified(self,data,expected):
        path=self.path(expected)
        if not hmac.compare_digest(self._digest(data),expected):raise ValueError("Content integrity failure")
        self.write(path,data)
        return expected
    def get(self,digest):
        data=self.read(self.path(digest))
        if not hmac.compare_digest(self._digest(data),digest):raise ValueError("Content integrity failure")
        return data
