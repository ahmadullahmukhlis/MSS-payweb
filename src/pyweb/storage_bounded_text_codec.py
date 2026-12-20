class TextDisk:
    def __init__(self,storage,*,max_bytes=1048576):
        if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid byte limit")
        self.storage,self.max_bytes=storage,max_bytes
    def put(self,name,text,*,overwrite=True):
        if type(overwrite) is not bool:raise ValueError("Invalid overwrite policy")
        if not isinstance(text,str):raise TypeError("Expected text")
        if len(text)>self.max_bytes:raise ValueError("Text exceeds limit")
        raw=text.encode("utf-8")
        if len(raw)>self.max_bytes:raise ValueError("Text exceeds limit")
        if overwrite:return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes)
        return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes,overwrite=False)
    def get(self,name):
        with self.storage.open_read(name) as stream:raw=stream.read(self.max_bytes+1)
        if len(raw)>self.max_bytes:raise ValueError("Text exceeds limit")
        return raw.decode("utf-8",errors="strict")

    def put_lines(self,name,lines):
        parts=[];size=0
        for line in lines:
            if not isinstance(line,str) or "\n" in line or "\r" in line:raise ValueError("Expected single lines")
            size+=len(line.encode("utf-8"))+1
            if size>self.max_bytes:raise ValueError("Text exceeds limit")
            parts.append(line+"\n")
        return self.put(name,"".join(parts))

    def get_lines(self,name):
        return tuple(self.get(name).splitlines())

    def line_count(self,name):
        return len(self.get_lines(name))

    def byte_count(self,name):
        return len(self.get(name).encode("utf-8"))

    def copy_text(self,source,destination):
        return self.put(destination,self.get(source))

    def get_normalized(self,name):
        return self.get(name).replace("\r\n","\n").replace("\r","\n")

    def text_digest(self,name):
        import hashlib
        return hashlib.sha256(self.get(name).encode("utf-8")).hexdigest()

    def matches_text(self,name,text):
        import hashlib,hmac
        return hmac.compare_digest(self.text_digest(name),hashlib.sha256(text.encode("utf-8")).hexdigest())

    def read_line_window(self,name,offset,count):
        if type(offset) is not int or type(count) is not int or offset<0 or not 0<=count<=1000:raise ValueError("Invalid line window")
        return self.get_lines(name)[offset:offset+count]

    def find_lines(self,name,needle,maximum=100):
        if not isinstance(needle,str) or not needle or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid search")
        from itertools import islice
        return tuple(islice(((i,line) for i,line in enumerate(self.get_lines(name),1) if needle in line),maximum))
