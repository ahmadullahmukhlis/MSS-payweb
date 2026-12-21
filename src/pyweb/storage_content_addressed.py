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

    def put_json(self,value):
        import json
        return self.put(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8'))

    def get_json(self,digest):
        import json
        return json.loads(self.get(digest))

    def exists(self,digest):
        try: self.get(digest)
        except (KeyError,FileNotFoundError): return False
        return True

    def put_stream(self,chunks):
        data=bytearray()
        for chunk in chunks:
            if not isinstance(chunk,bytes): raise TypeError('expected bytes')
            data.extend(chunk)
            if len(data)>self.max_bytes: raise ValueError('content exceeds budget')
        return self.put(bytes(data))

    def get_chunks(self,digest,chunk_size=65536):
        if type(chunk_size) is not int or chunk_size<1: raise ValueError('invalid chunk size')
        data=self.get(digest)
        for offset in range(0,len(data),chunk_size): yield data[offset:offset+chunk_size]

    def put_text_many(self,texts):
        return [self.put_text(text) for text in texts]

    def get_text_many(self,digests):
        return [self.get_text(digest) for digest in digests]

    def verify_many(self,digests):
        return {digest:self.exists(digest) for digest in digests}

    def copy_many_to(self,digests,target):
        return [self.copy_to(digest,target) for digest in digests]

    def size(self,digest):
        return len(self.get(digest))
