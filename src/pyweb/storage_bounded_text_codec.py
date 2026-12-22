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

    def get_or(self,name,default=None):
        try: return self.get(name)
        except (FileNotFoundError,KeyError): return default

    def put_json(self,name,value,*,overwrite=True):
        from .json_serialization import dumps
        return self.put(name,dumps(value),overwrite=overwrite)

    def get_json(self,name):
        from .json_serialization import strict_loads
        return strict_loads(self.get(name),max_bytes=self.max_bytes)

    def starts_with(self,name,prefix):
        if not isinstance(prefix,str): raise TypeError('Expected prefix')
        return self.get(name).startswith(prefix)

    def ends_with(self,name,suffix):
        if not isinstance(suffix,str): raise TypeError('Expected suffix')
        return self.get(name).endswith(suffix)

    def character_count(self,name):
        return len(self.get(name))

    def read_many(self,names,*,max_total=1048576):
        if not isinstance(names,(tuple,list)) or len(names)>100 or len(set(names))!=len(names) or type(max_total) is not int or max_total<0: raise ValueError('Invalid read batch')
        rows={};total=0
        for name in names:
            text=self.get(name);total+=len(text.encode())
            if total>max_total: raise ValueError('Read budget exceeded')
            rows[name]=text
        return rows

    def line_matches(self,name,predicate,*,maximum=100):
        if not callable(predicate) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid search')
        from itertools import islice
        return tuple(islice(((i,v) for i,v in enumerate(self.get_lines(name),1) if predicate(v) is True),maximum))

    def with_budget(self,max_bytes):
        return TextDisk(self.storage,max_bytes=max_bytes)

    def put_normalized(self,name,text,*,overwrite=True):
        if not isinstance(text,str): raise TypeError('Expected text')
        return self.put(name,text.replace('\r\n','\n').replace('\r','\n'),overwrite=overwrite)

    def encode_checked(self,text):
        if not isinstance(text,str): raise TypeError('Expected text')
        if len(text)>self.max_bytes: raise ValueError('Text exceeds limit')
        raw=text.encode('utf-8')
        if len(raw)>self.max_bytes: raise ValueError('Text exceeds limit')
        return raw

    def text_report(self,name):
        import hashlib
        raw=self.encode_checked(self.get(name));text=raw.decode('utf-8')
        return {'bytes':len(raw),'characters':len(text),'lines':len(text.splitlines()),'sha256':hashlib.sha256(raw).hexdigest()}

    def require_digest(self,name,expected):
        import hmac,re
        if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected): raise ValueError('Invalid digest')
        text=self.get(name);import hashlib
        if not hmac.compare_digest(hashlib.sha256(self.encode_checked(text)).hexdigest(),expected): raise ValueError('Text digest mismatch')
        return text

    def put_verified(self,name,text,expected,*,overwrite=True):
        import hashlib,hmac,re
        raw=self.encode_checked(text)
        if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),expected): raise ValueError('Text digest mismatch')
        return self.put(name,text,overwrite=overwrite)

    def text_prefix(self,name,count):
        if type(count) is not int or not 0<=count<=self.max_bytes: raise ValueError('Invalid character count')
        return self.get(name)[:count]

    def text_suffix(self,name,count):
        if type(count) is not int or not 0<=count<=self.max_bytes: raise ValueError('Invalid character count')
        return self.get(name)[-count:] if count else ''

    def read_required_lines(self,name,*,minimum=1,maximum=1000):
        if any(type(v) is not int for v in (minimum,maximum)) or not 0<=minimum<=maximum<=100000: raise ValueError('Invalid line budget')
        lines=self.get_lines(name)
        if not minimum<=len(lines)<=maximum: raise ValueError('Line budget exceeded')
        return lines

    def text_manifest(self,names,*,max_total=1048576):
        import hashlib
        return {k:hashlib.sha256(v.encode('utf-8')).hexdigest() for k,v in self.read_many(names,max_total=max_total).items()}

    def verify_manifest(self,manifest,*,max_total=1048576):
        import hmac,re
        if not isinstance(manifest,dict) or len(manifest)>100 or any(not isinstance(k,str) or not isinstance(v,str) or not re.fullmatch(r'[a-f0-9]{64}',v) for k,v in manifest.items()): raise ValueError('Invalid manifest')
        actual=self.text_manifest(list(manifest),max_total=max_total)
        if any(not hmac.compare_digest(v,manifest[k]) for k,v in actual.items()): raise ValueError('Manifest mismatch')
        return actual

    def copy_verified(self,source,destination,expected,*,overwrite=False):
        return self.put_verified(destination,self.require_digest(source,expected),expected,overwrite=overwrite)

    def transform_preview(self,name,transform):
        from .orm_tools import sync_call
        import hashlib
        if not callable(transform):raise TypeError('Expected transform')
        before=self.get(name);after=sync_call(transform,before);raw=self.encode_checked(after)
        return {'before':hashlib.sha256(before.encode()).hexdigest(),'after':hashlib.sha256(raw).hexdigest(),'text':after,'bytes':len(raw)}

    def transform_copy(self,source,destination,transform,*,overwrite=False):
        row=self.transform_preview(source,transform)
        return self.put_verified(destination,row['text'],row['after'],overwrite=overwrite)

    def transform_authorized(self,source,destination,transform,*,actor,authorize,overwrite=False):
        from .orm_tools import sync_call
        if actor is None or not callable(authorize) or sync_call(authorize,actor,source,'read') is not True or sync_call(authorize,actor,destination,'write') is not True:raise PermissionError('Transform denied')
        return self.transform_copy(source,destination,transform,overwrite=overwrite)

    def filter_lines_to(self,source,destination,predicate,*,overwrite=False):
        from .orm_tools import sync_call
        if not callable(predicate):raise TypeError('Expected predicate')
        return self.transform_copy(source,destination,lambda text:'\n'.join(v for v in text.splitlines() if sync_call(predicate,v) is True),overwrite=overwrite)

    def map_lines_to(self,source,destination,transform,*,overwrite=False):
        from .orm_tools import sync_call
        if not callable(transform):raise TypeError('Expected transform')
        def change(text):
            rows=[sync_call(transform,v) for v in text.splitlines()]
            if any(not isinstance(v,str) or '\n' in v or '\r' in v for v in rows):raise ValueError('Expected single lines')
            return '\n'.join(rows)
        return self.transform_copy(source,destination,change,overwrite=overwrite)

    def read_with_encoding(self,name,encoding):
        if encoding not in ('utf-8','utf-8-sig','utf-16-le','utf-16-be'):raise ValueError('Unsupported encoding')
        with self.storage.open_read(name) as stream:raw=stream.read(self.max_bytes+1)
        if not isinstance(raw,bytes) or len(raw)>self.max_bytes:raise ValueError('Text exceeds limit')
        return raw.decode(encoding,errors='strict')

    def transcode_to_utf8(self,source,destination,encoding,*,overwrite=False):
        return self.put(destination,self.read_with_encoding(source,encoding),overwrite=overwrite)

    def read_line_batches(self,name,*,size=100):
        if type(size) is not int or not 1<=size<=1000:raise ValueError('Invalid batch size')
        rows=self.get_lines(name)
        return tuple(rows[i:i+size] for i in range(0,len(rows),size))

    def require_line_length(self,name,maximum):
        if type(maximum) is not int or maximum<0:raise ValueError('Invalid limit')
        rows=self.get_lines(name)
        if any(len(v)>maximum for v in rows):raise ValueError('Line exceeds limit')
        return rows

    def text_compare(self,left,right):
        a,b=self.get(left),self.get(right)
        return {'equal':a==b,'byte_delta':len(b.encode())-len(a.encode()),'line_delta':len(b.splitlines())-len(a.splitlines())}
