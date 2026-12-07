import hashlib,json,os
from pathlib import Path
from .filesystem import Storage
class LocalStorage(Storage):
    def put_text(self,name,text,encoding='utf-8'):return self.put(name,text.encode(encoding))
    def get_text(self,name,encoding='utf-8'):return self.get(name).decode(encoding)
    def put_json(self,name,value):return self.put_text(name,json.dumps(value,ensure_ascii=False,allow_nan=False))
    def get_json(self,name):return json.loads(self.get_text(name))
    def checksum(self,name,algorithm='sha256'):
        if algorithm not in ('sha256','sha512'):raise ValueError('Unsupported digest')
        h=hashlib.new(algorithm)
        with self.open_read(name) as f:
            for chunk in iter(lambda:f.read(65536),b''):h.update(chunk)
        return h.hexdigest()
    def chunks(self,name,size=65536):
        if type(size) is not int or not 1<=size<=1048576:raise ValueError('Invalid chunk size')
        with self.open_read(name) as f:yield from iter(lambda:f.read(size),b'')
    def make_directory(self,name):self.path(name).mkdir(parents=True,exist_ok=True)
    def remove_directory(self,name):self.path(name).rmdir()
    def directories(self,name=None):
        root=self.root if name is None else self.path(name)
        return sorted(p.relative_to(self.root).as_posix() for p in root.iterdir() if not p.is_symlink() and p.is_dir())
    def size(self,name):return self.metadata(name)['size']
    def last_modified(self,name):return self.metadata(name)['modified_at']
    def copy_to(self,name,target,destination,*,max_bytes=None):
        if not callable(getattr(target,'put_stream',None)):raise TypeError('Streaming disk required')
        return target.put_stream(destination,self.chunks(name),max_bytes=max_bytes)
