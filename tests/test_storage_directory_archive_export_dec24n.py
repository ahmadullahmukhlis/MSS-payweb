from io import BytesIO
from zipfile import ZipFile
import hashlib
import pytest
from pyweb.storage_directory_archive_export import archive_bytes,archive_publish,archive_entries

class ShortReader(BytesIO):
    def read(self,n=-1):
        assert 0<n<=65536
        return super().read(min(n,7))

class Store:
    def __init__(self,data):self.data=data;self.opens=[];self.published=[]
    def open_read(self,key):
        self.opens.append(key)
        return ShortReader(self.data[key])
    def put_stream(self,name,chunks,**options):
        self.published.append((name,b"".join(chunks),options))

def test_short_reads_stream_complete_contents():
    raw=b"hello"*20000
    store=Store({"a":raw})
    data,manifest=archive_bytes(store,[("a","folder/a.txt")],maximum=len(raw))
    assert manifest==({"name":"folder/a.txt","bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},)
    with ZipFile(BytesIO(data)) as z:assert z.read("folder/a.txt")==raw
    assert data==archive_bytes(store,[("a","folder/a.txt")],maximum=len(raw))[0]

def test_output_and_input_budget_prevent_publication():
    store=Store({"a":b"x"*100})
    target=Store({})
    for options in ({"maximum":99},{"maximum":100,"max_output":40}):
        with pytest.raises(ValueError):
            archive_publish(store,target,[("a","file.txt")],"output.zip",**options)
    assert target.published==[]

def test_file_directory_collision_preflight():
    store=Store({"a":b"a","b":b"b"})
    with pytest.raises(ValueError):
        archive_bytes(store,[("a","folder"),("b","folder/file")])
    assert store.opens==[]
