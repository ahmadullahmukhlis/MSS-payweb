import io
import pytest
from pyweb import storage_ndjson_import_validation as m
class Store:
    def open_read(self,name): return io.BytesIO(b'{"id":1,"name":"a"}\n{"id":2,"name":"b"}\n')
s=Store()
schema={'id':int,'name':str}

def test_import_schema():
    assert m.import_schema(schema,['id'])==(schema,('id',))

def test_typed_import_plan():
    assert m.typed_import_plan(s,'x',identity='id',fields=schema,required=['id'])['count']==2

def test_typed_import_report():
    assert m.typed_import_report(s,'x',identity='id',fields=schema,required=['id'])['fields']=={'id':2,'name':2}

def test_typed_import_transaction():
    assert _transaction()==2

def test_import_identity_difference():
    assert m.import_identity_difference([1,2],[2,3])=={'added':{3},'removed':{1},'retained':{2}}

def test_require_import_count():
    assert m.require_import_count({'count':2},2)=={'count':2}

def test_require_import_identities():
    assert m.require_import_identities({'count':2,'identities':(1,2)},[1,2])['count']==2

def test_import_field_projection():
    assert m.import_field_projection({'records':({'id':1,'name':'a'},)},['id'])==({'id':1},)

def test_typed_import_checked():
    assert m.typed_import_checked(s,'x',lambda r:r['id'],expected_count=2,identity='id',fields=schema,required=['id'])==(1,2)

def test_typed_import_authorized_transaction():
    assert _authorized()==2

from contextlib import contextmanager
class DB:
    @contextmanager
    def transaction(self): yield []
def _transaction():
    return m.typed_import_transaction(DB(),s,'x',lambda session,row:session.append(row),identity='id',fields=schema,required=['id'])
def _authorized():
    return m.typed_import_authorized_transaction(DB(),s,'x',lambda session,row:session.append(row),actor='admin',authorize=lambda a,r:True,identity='id',fields=schema,required=['id'])
