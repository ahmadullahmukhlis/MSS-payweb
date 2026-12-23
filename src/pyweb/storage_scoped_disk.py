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
