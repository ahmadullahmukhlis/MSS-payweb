from pyweb import storage_atomic_ndjson_export as m
import pytest
records=[{'id':1},{'id':2},{'id':3}]
class Disk:
    def __init__(self):self.data={}
    def put_stream(self,name,chunks,**kw):self.data[name]=b''.join(chunks);return name

def test_export_partition_plan():
    assert len(m.export_partition_plan(records,batch_size=2))==2

def test_export_partition_manifest():
    assert m.export_partition_manifest(m.export_partition_plan(records))[0]['rows']==3

def test_export_partition_report():
    assert m.export_partition_report(m.export_partition_plan(records))['rows']==3

def test_export_partition_verify():
    assert len(m.export_partition_verify(m.export_partition_plan(records),m.export_partition_manifest(m.export_partition_plan(records))))==1

def test_export_partition_names():
    assert m.export_partition_names('export',2)==('export-00000.ndjson','export-00001.ndjson')

def test_export_partition_write():
    assert m.export_partition_write(Disk(),'out',m.export_partition_plan(records),m.export_partition_manifest(m.export_partition_plan(records)))==('out-00000.ndjson',)

def test_export_partition_join():
    assert m.export_partition_join(m.export_partition_plan(records),m.export_partition_manifest(m.export_partition_plan(records)))==m.encode_records(records)

def test_export_partition_read():
    assert _read()==m.export_partition_plan(records)

def test_export_partition_authorized():
    assert m.export_partition_authorized(Disk(),'out',records,actor=1,authorize=lambda *v:True)==('out-00000.ndjson',)

def test_export_partition_checkpoint():
    assert m.export_partition_checkpoint(m.export_partition_plan(records,batch_size=1),[0])['pending']==(1,2)

def _read():
    from io import BytesIO
    d=Disk();rows=m.export_partition_plan(records);manifest=m.export_partition_manifest(rows)
    m.export_partition_write(d,'out',rows,manifest);d.open_read=lambda k:BytesIO(d.data[k])
    return m.export_partition_read(d,'out',manifest)
