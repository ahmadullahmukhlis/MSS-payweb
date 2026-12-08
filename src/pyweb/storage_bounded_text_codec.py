class TextDisk:
    def __init__(self,storage,*,max_bytes=1048576):
        if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid byte limit")
        self.storage,self.max_bytes=storage,max_bytes
    def put(self,name,text):
        if not isinstance(text,str):raise TypeError("Expected text")
        raw=text.encode("utf-8")
        if len(raw)>self.max_bytes:raise ValueError("Text exceeds limit")
        return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes)
    def get(self,name):
        with self.storage.open_read(name) as stream:raw=stream.read(self.max_bytes+1)
        if len(raw)>self.max_bytes:raise ValueError("Text exceeds limit")
        return raw.decode("utf-8",errors="strict")
