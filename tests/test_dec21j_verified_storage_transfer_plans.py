from io import BytesIO
from hashlib import sha256
from types import SimpleNamespace

from pyweb.storage_verified_cross_disk_transfer import transfer_manifest_row, prepare_transfer_plan, transfer_plan_summary, preflight_transfer, preflight_transfer_plan, transfer_new, transfer_plan_authorized, verify_transfer_plan, transfer_plan_targets, transfer_plan_bytes_remaining

def test_transfer_manifest_row():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert transfer_manifest_row('a','b',digest,3,3)['expected_size']==3


def test_prepare_transfer_plan():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert len(prepare_transfer_plan([row]))==1


def test_transfer_plan_summary():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert transfer_plan_summary([row])['max_bytes']==3


def test_preflight_transfer():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert preflight_transfer(source,row)['bytes']==3


def test_preflight_transfer_plan():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert len(preflight_transfer_plan(source,[row]))==1


def test_transfer_new():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert transfer_new(source,dest,row)==b'abc'


def test_transfer_plan_authorized():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert transfer_plan_authorized(source,dest,[row],actor='u',authorize=lambda *a:True)==(b'abc',)


def test_verify_transfer_plan():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert verify_transfer_plan(source,[{**row,'target':'a'}])[0]['bytes']==3


def test_transfer_plan_targets():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert transfer_plan_targets([row])==('b',)


def test_transfer_plan_bytes_remaining():
    digest=sha256(b'abc').hexdigest();row={'name':'a','target':'b','expected_sha256':digest,'max_bytes':3,'expected_size':3}
    source=SimpleNamespace(open_read=lambda n:BytesIO(b'abc'));dest=SimpleNamespace(put_stream=lambda n,chunks,**kw:b''.join(chunks))
    assert transfer_plan_bytes_remaining([row],max_total_bytes=10)==7
