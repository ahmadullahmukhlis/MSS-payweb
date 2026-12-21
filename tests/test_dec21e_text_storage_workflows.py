from pyweb.storage_bounded_text_codec import TextDisk

def test_get_or():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.get_or('missing','x')=='x'

def test_put_json():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.put_json('j',{'a':1}) is None and d.get('j')=='{"a":1}'

def test_get_json():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.put_json('j',{'a':1}) is None and d.get_json('j')=={'a':1}

def test_starts_with():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.starts_with('a','alpha')

def test_ends_with():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.ends_with('a','beta\n')

def test_character_count():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.character_count('a')==11

def test_read_many():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.read_many(['a'])=={'a':'alpha\nbeta\n'}

def test_line_matches():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.line_matches('a',lambda v:v.startswith('b'))==((2,'beta'),)

def test_with_budget():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.with_budget(32).max_bytes==32

def test_put_normalized():
    from io import BytesIO
    class Disk:
        data={'a':b'alpha\nbeta\n'}
        def open_read(self,name): return BytesIO(self.data[name])
        def put_stream(self,name,chunks,**options): self.data[name]=b''.join(chunks)
    d=TextDisk(Disk())
    assert d.put_normalized('b','a\r\nb') is None and d.get('b')=='a\nb'
