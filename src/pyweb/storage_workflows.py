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
