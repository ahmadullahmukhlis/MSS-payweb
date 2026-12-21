from pyweb import storage_atomic_ndjson_export as m
import pytest
rows=[{'id':1,'name':'A'},{'id':2,'name':'B'}]
fields={'id':int,'name':str}

def test_export_schema():
    assert m.export_schema(fields,required=['id'])['required']==('id',)

def test_export_validate_schema():
    assert m.export_validate_schema(rows[0],m.export_schema(fields,required=['id']))==rows[0]

def test_export_typed_records():
    assert tuple(m.export_typed_records(rows,m.export_schema(fields)))==tuple(rows)

def test_export_typed_manifest():
    assert m.export_typed_manifest(rows,m.export_schema(fields))['rows']==2

def test_export_typed_bytes():
    assert m.export_typed_bytes(rows,m.export_schema(fields)).count(b'\n')==2

def test_export_typed_unique():
    assert list(m.export_typed_unique(rows,m.export_schema(fields),'id'))==rows

def test_export_typed_write():
    assert _write()==m.export_typed_bytes(rows,m.export_schema(fields))

def test_export_schema_document():
    assert m.export_schema_document(m.export_schema(fields))['fields']=={'id':'int','name':'str'}

def test_export_schema_from_document():
    assert m.export_schema_from_document(m.export_schema_document(m.export_schema(fields)))==m.export_schema(fields)

def test_export_schema_digest():
    assert len(m.export_schema_digest(m.export_schema(fields)))==64

def _write():
    class Disk:
        def put_stream(self,name,chunks,**policy): return b''.join(chunks)
    return m.export_typed_write(Disk(),'x',rows,m.export_schema(fields))
def test_wrong_type():
    with pytest.raises(ValueError): m.export_validate_schema({'id':True},m.export_schema(fields))
