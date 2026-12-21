from threading import Lock
from io import BytesIO
from pyweb.storage_atomic_json_document import JsonDocuments
class S:
    def __init__(self):self.values={}
    def open_read(self,name):return BytesIO(self.values[name])
    def put_stream(self,name,chunks,**kwargs):self.values[name]=b''.join(chunks)
def _upgrade(fn,d):
    from pyweb.storage_atomic_json_document import document_versioned,document_canonical_digest
    value=document_versioned(1,1);d.put('x',value)
    return fn(d,'x',document_canonical_digest(value),source=1,target=2,migrate=lambda v:v+1,lock=Lock())

from pyweb.storage_atomic_json_document import document_bytes, document_decode, document_canonical_digest, document_merge, document_remove, document_compare_swap, document_patch_if_current, document_snapshot, document_versioned, document_upgrade

def test_document_bytes():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_bytes({'b':2,'a':1})==b'{"a":1,"b":2}'


def test_document_decode():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_decode(b'{"a":1}')=={'a':1}


def test_document_canonical_digest():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_canonical_digest({'a':1})==document_canonical_digest({'a':1})


def test_document_merge():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_merge({'a':1},{'b':2})=={'a':1,'b':2}


def test_document_remove():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_remove({'a':1},['a'])=={}


def test_document_compare_swap():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_compare_swap(d,'x',document_canonical_digest({'a':1}),lambda v:{'a':2},lock=Lock())==document_canonical_digest({'a':2})


def test_document_patch_if_current():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_patch_if_current(d,'x',document_canonical_digest({'a':1}),{'b':2},lock=Lock()) is not None


def test_document_snapshot():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_snapshot(d,'x')['value']=={'a':1}


def test_document_versioned():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert document_versioned(1,2)=={'version':2,'value':1}


def test_document_upgrade():
    d=JsonDocuments(S());d.put('x',{'a':1})
    assert _upgrade(document_upgrade,d) is not None
