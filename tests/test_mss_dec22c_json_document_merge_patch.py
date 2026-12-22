from pyweb import storage_atomic_json_document as m
import io,threading,pytest
class Disk:
    def __init__(self):self.data={'a':b'{"a":1,"b":{"x":1}}'}
    def open_read(self,k):return io.BytesIO(self.data[k])
    def put_stream(self,k,chunks,**options):self.data[k]=b''.join(chunks);return k
def docs():return m.JsonDocuments(Disk())

def test_merge_patch_value():
    assert m.merge_patch_value({'a':1,'b':{'x':1}},{'a':None,'b':{'y':2}})=={'b':{'x':1,'y':2}}

def test_merge_patch_preview():
    assert m.merge_patch_preview({'a':1},{'a':2})['value']=={'a':2}

def test_merge_patch_changed():
    assert not m.merge_patch_changed({'a':1},{'a':1})

def test_merge_patch_if_current():
    assert _patch()['a']==2

def test_merge_patch_authorized():
    assert _patch(True)['a']==2

def test_merge_patch_require_fields():
    assert m.merge_patch_require_fields({'a':1},{'b':2},['a'])=={'a':1,'b':2}

def test_merge_patch_sequence():
    assert m.merge_patch_sequence({'a':1},[{'b':2},{'a':None}])=={'b':2}

def test_merge_patch_sequence_if_current():
    assert _sequence()=={'b':{'x':1},'c':3}

def test_merge_patch_field_report():
    assert m.merge_patch_field_report({'a':1},{'b':2})['added']==('b',)

def test_merge_patch_validate():
    assert m.merge_patch_validate({'a':1},{'b':2},lambda v:v['b']==2)=={'a':1,'b':2}

def _patch(authorized=False):
    d=docs();expected=m.document_snapshot(d,'a')['digest']
    if authorized:m.merge_patch_authorized(d,'a',expected,{'a':2},actor=1,authorize=lambda *v:True,lock=threading.Lock())
    else:m.merge_patch_if_current(d,'a',expected,{'a':2},lock=threading.Lock())
    return d.get('a')
def _sequence():
    d=docs();m.merge_patch_sequence_if_current(d,'a',m.document_snapshot(d,'a')['digest'],[{'a':None},{'c':3}],lock=threading.Lock());return d.get('a')
