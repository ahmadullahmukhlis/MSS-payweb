import pytest
from pyweb import storage_bounded_text_codec as m
from io import BytesIO
class Storage:
    def __init__(self):self.data={}
    def put_stream(self,name,chunks,*,max_bytes):self.data[name]=b"".join(chunks)
    def open_read(self,name):return BytesIO(self.data[name])
def disk():
    return m.TextDisk(Storage(),max_bytes=32)

def test_put_lines():
    d=disk();d.put_lines("x",["a","b"]);assert d.get("x")=="a\nb\n"

def test_get_lines():
    d=disk();d.put("x","a\nb");assert d.get_lines("x")==("a","b")

def test_line_count():
    d=disk();d.put("x","a\nb");assert d.line_count("x")==2

def test_byte_count():
    d=disk();d.put("x","é");assert d.byte_count("x")==2

def test_copy_text():
    d=disk();d.put("a","x");d.copy_text("a","b");assert d.get("b")=="x"

def test_get_normalized():
    d=disk();d.put("x","a\r\nb");assert d.get_normalized("x")=="a\nb"

def test_text_digest():
    d=disk();d.put("x","a");assert len(d.text_digest("x"))==64

def test_matches_text():
    d=disk();d.put("x","a");assert d.matches_text("x","a")

def test_read_line_window():
    d=disk();d.put("x","a\nb\nc");assert d.read_line_window("x",1,1)==("b",)

def test_find_lines():
    d=disk();d.put("x","a\nb\na");assert d.find_lines("x","a",1)==((1,"a"),)
