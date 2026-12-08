import hashlib
import hmac

class ContentStore:
    def __init__(self,write,read,*,prefix="objects",max_bytes=10485760):
        if not callable(write) or not callable(read) or not prefix or "/" in prefix or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid store")
        self.write,self.read,self.prefix,self.max_bytes=write,read,prefix,max_bytes
    def path(self,digest):
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):raise ValueError("Invalid digest")
        return f"{self.prefix}/{digest[:2]}/{digest}"
    def put(self,data):
        if not isinstance(data,bytes) or len(data)>self.max_bytes:raise ValueError("Invalid content")
        digest=hashlib.sha256(data).hexdigest()
        self.write(self.path(digest),data)
        return digest
    def get(self,digest):
        data=self.read(self.path(digest))
        if not isinstance(data,bytes) or len(data)>self.max_bytes or not hmac.compare_digest(hashlib.sha256(data).hexdigest(),digest):raise ValueError("Content integrity failure")
        return data
