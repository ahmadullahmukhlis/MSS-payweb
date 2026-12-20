import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.queue_authorized_payload_projection import projected_job
class DB:
    def __init__(self,payload='{"name":"A","secret":"private","null":null}'): self.payload=payload
    @contextmanager
    def transaction(self): yield self
    def get(self,model,identity):
        return SimpleNamespace(id=identity,name='mail',state='pending',attempts=0,available=0,payload=self.payload) if identity==1 else None
def run(fields,**kw):
    opts=dict(actor='admin',authorize=lambda *a:True)
    payload=kw.pop('raw','{"name":"A","secret":"private","null":null}')
    identity=kw.pop('identity',1)
    opts.update(kw)
    return projected_job(SimpleNamespace(db=DB(payload)),identity,fields=fields,**opts)

def test_selected_fields():
    assert run(['name'])['payload']=={'name':'A'}

def test_secret_not_returned():
    assert 'private' not in repr(run(['name']))

def test_null_preserved():
    assert run(['null'])['payload']=={'null':None}

def test_missing_field():
    assert run(['missing'])['payload']=={}

def test_metadata_only():
    assert 'payload' not in run([],raw='invalid-json')

def test_unauthorized():
    assert run(['name'],authorize=lambda *a:False,raw='invalid-json') is None

def test_missing_job():
    assert run(['name'],identity=2) is None

def test_non_object():
    with pytest.raises(ValueError): run(['name'],raw='[]')

def test_duplicate_field():
    with pytest.raises(ValueError): run(['name','name'])

def test_field_limit():
    with pytest.raises(ValueError): run(['name','null'],maximum=1)
