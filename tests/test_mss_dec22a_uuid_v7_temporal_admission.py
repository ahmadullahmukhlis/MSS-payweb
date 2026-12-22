from pyweb import validation_uuid_versions as m
from datetime import datetime,timezone,timedelta
from uuid import UUID
import pytest
def uid(ms):
    return str(UUID(int=(ms<<80)|(7<<76)|(2<<62)|1))
u=uid(1000);v=uid(2000);epoch=datetime(1970,1,1,tzinfo=timezone.utc)

def test_uuid_v7_milliseconds():
    assert m.uuid_v7_milliseconds(u)==1000

def test_uuid_v7_window():
    assert m.uuid_v7_window(u,epoch,epoch+timedelta(seconds=2))

def test_uuid_v7_require_window():
    assert str(m.uuid_v7_require_window(u,epoch,epoch+timedelta(seconds=2)))==u

def test_uuid_v7_sorted():
    assert m.uuid_v7_sorted([v,u])==(u,v)

def test_uuid_v7_require_order():
    assert m.uuid_v7_require_order([u,v])==(u,v)

def test_uuid_v7_time_groups():
    assert m.uuid_v7_time_groups([v,u])[1000]==(u,)

def test_uuid_v7_time_span():
    assert m.uuid_v7_time_span([u,v])==1000

def test_uuid_v7_require_span():
    assert len(m.uuid_v7_require_span([u,v],1000))==2

def test_uuid_v7_batch_window():
    assert m.uuid_v7_batch_window([u,v],epoch,epoch+timedelta(seconds=2))==(u,)

def test_uuid_v7_require_fresh():
    assert m.uuid_v7_require_fresh(u,epoch+timedelta(seconds=2),max_age_ms=1000)==epoch+timedelta(seconds=1)

def test_reversed():
    with pytest.raises(ValueError): m.uuid_v7_require_order([v,u])
