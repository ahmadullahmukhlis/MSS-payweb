from io import BytesIO
from contextlib import contextmanager
import pytest
from pyweb.storage_ndjson_import_validation import decode_record
class S:
    def open_read(self,name):return BytesIO(b'{"id":1}\n{"id":2}\n')
class DB:
    @contextmanager
    def transaction(self):yield object()

from pyweb.storage_ndjson_import_validation import record_identity, record_schema, typed_records, project_records, record_batches, record_import_plan, record_import_checked, record_import_transaction, record_import_report, record_import_authorized

def test_record_identity():
    s=S()
    assert record_identity({'id':1},'id')==1


def test_record_schema():
    s=S()
    assert record_schema({'id':1},{'id':int},required=['id'])=={'id':1}


def test_typed_records():
    s=S()
    assert list(typed_records(s,'x',{'id':int}))==[{'id':1},{'id':2}]


def test_project_records():
    s=S()
    assert list(project_records(s,'x',['id']))==[{'id':1},{'id':2}]


def test_record_batches():
    s=S()
    assert len(list(record_batches(s,'x',batch_size=1)))==2


def test_record_import_plan():
    s=S()
    assert record_import_plan(s,'x',identity='id')['count']==2


def test_record_import_checked():
    s=S()
    assert record_import_checked(s,'x',lambda v:v['id'],identity='id')==(1,2)


def test_record_import_transaction():
    s=S()
    assert record_import_transaction(DB(),s,'x',lambda session,row:None,identity='id')==2


def test_record_import_report():
    s=S()
    assert record_import_report(s,'x',identity='id')['fields']=={'id':2}


def test_record_import_authorized():
    s=S()
    assert record_import_authorized(s,'x',lambda v:v['id'],identity='id',actor=1,authorize=lambda *a:True)==(1,2)


def test_float_overflow_rejected():
    with pytest.raises(ValueError):decode_record(b'{"value":1e999}')
