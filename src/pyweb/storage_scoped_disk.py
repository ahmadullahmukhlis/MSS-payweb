"""Object operations confined to a trusted, configured prefix.

Authorization is checked for every operation. The wrapped disk itself must
not be exposed to untrusted application code.
"""
from .filesystem_object_key_policy import object_key,object_namespace
from .orm_tools import sync_call
from contextlib import contextmanager
from itertools import islice

class ScopedDisk:
    def __init__(self,disk,prefix,*,actor,authorize,read_only=True,max_bytes=10485760):
        self._disk=disk
        self._prefix=object_key(prefix)
        if actor is None or not callable(authorize) or type(read_only) is not bool or type(max_bytes) is not int or not 1<=max_bytes<=1073741824:
            raise ValueError("Invalid disk policy")
        self._actor,self._authorize,self._read_only,self._maximum=actor,authorize,read_only,max_bytes

    def _key(self,name,action):
        key=object_namespace(self._prefix,name)
        if action in ("write","delete") and self._read_only: raise PermissionError("Read-only disk")
        if sync_call(self._authorize,self._actor,action,key) is not True: raise PermissionError("Storage operation denied")
        return key

    def _limit(self,maximum):
        if maximum is None:return self._maximum
        if type(maximum) is not int or not 0<=maximum<=self._maximum:raise ValueError("Invalid byte budget")
        return maximum

    def get(self,name):
        return self.get_bounded(name,max_bytes=self._maximum)

    def get_bounded(self,name,*,max_bytes):
        key=self._key(name,"read");limit=self._limit(max_bytes)
        result=self._disk.get_bounded(key,max_bytes=limit)
        if not isinstance(result,bytes) or len(result)>limit:raise IOError("Invalid disk response")
        return result

    def put(self,name,data):
        if not isinstance(data,bytes):raise TypeError("Expected bytes")
        return self.put_stream(name,(data,),max_bytes=self._maximum)

    def put_stream(self,name,chunks,*,max_bytes=None):
        key=self._key(name,"write");limit=self._limit(max_bytes)
        def checked():
            total=0
            for index,chunk in enumerate(chunks):
                if index>=100000 or not isinstance(chunk,bytes):raise ValueError("Invalid byte chunk")
                total+=len(chunk)
                if total>limit:raise ValueError("Byte budget exceeded")
                yield chunk
        return self._disk.put_stream(key,checked(),max_bytes=limit)

    def exists(self,name):
        return self._disk.exists(self._key(name,"read"))

    def metadata(self,name):
        return self._disk.metadata(self._key(name,"read"))

    def delete(self,name):
        return self._disk.delete(self._key(name,"delete"))

    def iter_chunks(self,name,*,chunk_size=65536,max_bytes=None):
        key=self._key(name,"read");limit=self._limit(max_bytes)
        if type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid chunk size")
        total=0
        with self._disk.open_read(key) as source:
            while True:
                block=source.read(min(chunk_size,limit-total+1))
                if not isinstance(block,bytes):raise IOError("Invalid disk response")
                if not block:return
                total+=len(block)
                if total>limit:raise ValueError("Byte budget exceeded")
                yield block

    def copy(self,source,destination,*,max_bytes=None):
        a=self._key(source,"read");b=self._key(destination,"write");limit=self._limit(max_bytes)
        if a==b:raise ValueError("Source and destination must differ")
        return self._disk.put_stream(b,self.iter_chunks(source,max_bytes=limit),max_bytes=limit)

    def subdisk(self,prefix,*,read_only=True,max_bytes=None):
        if type(read_only) is not bool:raise ValueError("Invalid read-only policy")
        return ScopedDisk(self._disk,object_namespace(self._prefix,prefix),actor=self._actor,authorize=self._authorize,read_only=self._read_only or read_only,max_bytes=self._limit(max_bytes))


    def _selection(self,names,action):
        from .filesystem_object_key_policy import object_key_inventory
        names=object_key_inventory(names,maximum=100)
        # Resolve every key before touching the backing disk.
        return {name:self._key(name,action) for name in names}

    def get_text(self,name,*,max_bytes=None):
        return self.get_bounded(name,max_bytes=self._limit(max_bytes)).decode("utf-8")

    def put_text(self,name,text,*,max_bytes=None):
        if not isinstance(text,str):raise TypeError("Expected text")
        limit=self._limit(max_bytes)
        if len(text)>limit:raise ValueError("Byte budget exceeded")
        return self.put_stream(name,(text.encode("utf-8"),),max_bytes=limit)

    def get_json(self,name,*,max_bytes=None):
        from .storage_atomic_json_document import document_decode
        limit=min(self._limit(max_bytes),16777216)
        if limit<1:raise ValueError("Invalid JSON budget")
        return document_decode(self.get_bounded(name,max_bytes=limit),maximum=limit)

    def put_json(self,name,value,*,max_bytes=None):
        from .storage_atomic_json_document import document_bytes
        limit=min(self._limit(max_bytes),16777216)
        return self.put_stream(name,(document_bytes(value,maximum=limit),),max_bytes=limit)

    def get_object(self,name,**options):
        value=self.get_json(name,**options)
        if not isinstance(value,dict):raise ValueError("Expected JSON object")
        return value

    def get_array(self,name,**options):
        value=self.get_json(name,**options)
        if not isinstance(value,list):raise ValueError("Expected JSON array")
        return value

    def exists_many(self,names):
        rows=self._selection(names,"read")
        return {name:self._disk.exists(key) for name,key in rows.items()}

    def metadata_many(self,names):
        rows=self._selection(names,"read")
        return {name:self._disk.metadata(key) for name,key in rows.items()}

    def get_many(self,names,*,max_bytes=None):
        """Read selected objects under a single aggregate byte ceiling."""
        limit=self._limit(max_bytes)
        rows=self._selection(names,"read")
        result={}
        for name,key in rows.items():
            value=self._disk.get_bounded(key,max_bytes=limit)
            if not isinstance(value,bytes) or len(value)>limit:
                raise IOError("Invalid disk response")
            result[name]=value
            limit-=len(value)
        return result

    def checksum(self,name,*,max_bytes=None):
        import hashlib
        digest=hashlib.sha256()
        for chunk in self.iter_chunks(name,max_bytes=max_bytes):digest.update(chunk)
        return digest.hexdigest()
