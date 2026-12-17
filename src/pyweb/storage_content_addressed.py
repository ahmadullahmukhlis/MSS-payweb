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

    def digest_for(self,data):
        if not isinstance(data,bytes) or len(data)>self.max_bytes:raise ValueError("Invalid content")
        return hashlib.sha256(data).hexdigest()

    def verify_content(self,data,digest):
        self.path(digest)
        return hmac.compare_digest(self.digest_for(data),digest)

    def put_expected(self,data,digest):
        if not self.verify_content(data,digest):raise ValueError("Content integrity failure")
        return self.put(data)

    def put_text(self,text):
        if not isinstance(text,str):raise TypeError("Expected text")
        return self.put(text.encode("utf-8"))

    def get_text(self,digest):
        return self.get(digest).decode("utf-8")

    def metadata(self,digest):
        data=self.get(digest)
        return {"digest":digest,"bytes":len(data),"path":self.path(digest)}

    def put_many(self,items,*,max_total=10485760):
        if not isinstance(items,(list,tuple)) or len(items)>100 or type(max_total) is not int or max_total<0:raise ValueError("Invalid batch")
        for item in items:self.digest_for(item)
        if sum(map(len,items))>max_total:raise ValueError("Batch budget exceeded")
        return tuple(self.put(item) for item in items)

    def get_many(self,digests,*,max_total=10485760):
        if not isinstance(digests,(list,tuple)) or len(digests)>100 or type(max_total) is not int or max_total<0:raise ValueError("Invalid batch")
        result={};total=0
        for digest in digests:
            if digest in result:continue
            data=self.get(digest);total+=len(data)
            if total>max_total:raise ValueError("Batch budget exceeded")
            result[digest]=data
        return result

    def copy_to(self,digest,target):
        return target.put_expected(self.get(digest),digest)

    def with_budget(self,max_bytes):
        return ContentStore(self.write,self.read,prefix=self.prefix,max_bytes=max_bytes)

