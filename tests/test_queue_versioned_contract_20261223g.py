import pytest
from pydantic import BaseModel,ConfigDict
from pyweb import queue_versioned_contract as m
class V1(BaseModel):
    model_config=ConfigDict(extra='forbid')
    count:int
class V2(BaseModel):
    model_config=ConfigDict(extra='forbid')
    amount:int
def spec():return m.versioned_job({1:V1,2:V2},{1:lambda p:{'amount':p['count']}},lambda p:p.amount)

def test_versioned_job():
    with pytest.raises(ValueError):m.versioned_job({2:V2},{},lambda p:p)

def test_job_version():
    assert m.job_version(spec())==2

def test_job_document():
    assert m.job_document(spec(),1,{'count':3})=={'version':1,'payload':{'count':3}}

def test_job_decode():
    with pytest.raises(ValueError):m.job_decode(spec(),{'version':1,'payload':{'count':'3'}})

def test_upgrade_job():
    assert m.upgrade_job(spec(),{'version':1,'payload':{'count':3}})['payload']=={'amount':3}

def test_job_upgrade_preview():
    assert len(m.job_upgrade_preview(spec(),{'version':1,'payload':{'count':3}}))==2

def test_job_invoke():
    assert m.job_invoke(spec(),{'version':1,'payload':{'count':3}})==3

def test_versioned_handler():
    assert m.versioned_handler(spec())({'version':2,'payload':{'amount':4}})==4

def test_register_versioned_job():
    from unittest.mock import Mock
    q=Mock();m.register_versioned_job(q,'billing',spec());q.register.assert_called_once()

def test_dispatch_versioned_job():
    from unittest.mock import Mock
    q=Mock();m.dispatch_versioned_job(q,'billing',spec(),{'amount':4});q.dispatch.assert_called_once_with('billing',{'version':2,'payload':{'amount':4}},session=None,delay=0)
