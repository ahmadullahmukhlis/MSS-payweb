class S:
    def put_stream(self,name,chunks,**options):return b''.join(chunks)
from pyweb.storage_atomic_ndjson_export import export_manifest

from pyweb.storage_atomic_ndjson_export import validate_export_record, export_record_checked, export_unique_records, export_transform_records, export_record_batches, export_snapshot, export_snapshot_checked, export_snapshot_write, export_authorized_projection, export_snapshot_response

def test_validate_export_record():
    assert validate_export_record({'a':{'b':1}})=={'a':{'b':1}}


def test_export_record_checked():
    assert export_record_checked({'a':1})==b'{"a":1}\n'


def test_export_unique_records():
    assert list(export_unique_records([{'id':1}],'id'))==[{'id':1}]


def test_export_transform_records():
    assert list(export_transform_records([{'x':1}],lambda v:{'x':2}))==[{'x':2}]


def test_export_record_batches():
    assert len(list(export_record_batches([{'a':1}],batch_size=1)))==1


def test_export_snapshot():
    assert export_snapshot([{'a':1}])['rows']==1


def test_export_snapshot_checked():
    assert export_snapshot_checked([{'a':1}],export_manifest([{'a':1}]))['rows']==1


def test_export_snapshot_write():
    assert export_snapshot_write(S(),'x',[{'a':1}])==b'{"a":1}\n'


def test_export_authorized_projection():
    assert export_authorized_projection(S(),'x',[{'a':1,'b':2}],['a'],actor=1,authorize=lambda *a:True)==b'{"a":1}\n'


def test_export_snapshot_response():
    assert export_snapshot_response([{'a':1}]).body==b'{"a":1}\n'
