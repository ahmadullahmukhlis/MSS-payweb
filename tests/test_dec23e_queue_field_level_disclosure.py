import pytest
from unittest.mock import patch
from pyweb.queue_authorized_payload_projection import *

def allow(*args): return True

POLICY={"actor":"operator","authorize":allow,"authorize_field":allow}
def inspect(queue,identity,**kwargs):
    fields=kwargs.get("fields") or ()
    row={"id":identity,"name":"job"}
    if kwargs.get("include_payload"):
        row["payload"]={k:{"a":1,"b":"text"}[k] for k in fields if k in ("a","b")}
    return row

@pytest.fixture(autouse=True)
def stub():
    with patch("pyweb.queue_authorized_payload_projection.inspect_job",side_effect=inspect):
        yield

def test_inventory():
    assert payload_field_inventory(["a"])==("a",)
    with pytest.raises(ValueError): payload_field_inventory(["a","a"])

def test_denied_field():
    with pytest.raises(PermissionError): payload_field_policy("u",["a"],lambda *a:False)

def test_strict():
    assert strict_projected_job(None,1,fields=["a"],**POLICY)["payload"]=={"a":1}

def test_required_job():
    with patch("pyweb.queue_authorized_payload_projection.inspect_job",return_value=None):
        with pytest.raises(LookupError): require_projected_job(None,1,fields=["a"],**POLICY)

def test_missing_fields():
    with pytest.raises(LookupError): require_payload_fields(None,1,fields=["missing"],**POLICY)

def test_alias():
    assert projected_job_aliases(None,1,aliases={"amount":"a"},**POLICY)["payload"]=={"amount":1}

def test_batch():
    assert [r["id"] for r in projected_jobs(None,[1,2],fields=["a"],**POLICY)]==[1,2]

def test_json():
    assert '"a":1' in projected_job_json(None,1,fields=["a"],**POLICY)
    with pytest.raises(ValueError): projected_job_json(None,1,fields=["a"],maximum_bytes=1,**POLICY)

def test_redacted():
    assert projected_job_redacted(None,1,fields=["b"],redact=["b"],**POLICY)["payload"]=={"b":"[REDACTED]"}

def test_types():
    assert projected_job_contract(None,1,types={"a":int},**POLICY)["payload"]=={"a":1}
    with pytest.raises(ValueError): projected_job_contract(None,1,types={"a":str},**POLICY)
