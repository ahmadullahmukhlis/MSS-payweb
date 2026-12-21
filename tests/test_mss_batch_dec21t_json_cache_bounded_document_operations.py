from pyweb.cache_json_codec_adapter import JsonCache
import pytest
class Backend:
    def __init__(self): self.data={}
    def get(self,key): return self.data.get(key)
    def put(self,key,value,ttl): self.data[key]=value;return True
    def forget(self,key): return self.data.pop(key,None) is not None
def sample():
    c=JsonCache(Backend());c.put('a',{'x':1,'n':None});c.put('b',[1,2]);return c

def test_object_keys():
    assert sample().object_keys('a')==('x','n')

def test_object_has():
    assert sample().object_has('a','n')

def test_object_missing():
    assert sample().object_missing('a',['x','z'])==('z',)

def test_array_length():
    assert sample().array_length('b')==2

def test_array_slice():
    assert sample().array_slice('b',0,1)==[1]

def test_document_report():
    assert sample().document_report('b')['type']=='list'

def test_present_keys():
    assert sample().present_keys(['a','c'])==('a',)

def test_require_many():
    assert sample().require_many(['b'])=={'b':[1,2]}

def test_size_inventory():
    assert sample().size_inventory(['b','c'])=={'b':5,'c':None}

def test_validate_document():
    assert sample().validate_document('b',lambda v:len(v)==2)==[1,2]
