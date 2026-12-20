import pytest
from pydantic import BaseModel,ValidationError,ConfigDict
from pyweb.queue_payload_contracts import JobContract
class Payload(BaseModel):count:int
class StrictPayload(BaseModel):
    model_config=ConfigDict(strict=True)
    count:int
class Q:
    def register(self,n,h,**kw):self.h=h;self.options=kw
    def dispatch(self,n,p,**kw):return n,p,kw
def job(**kw):return JobContract(Q(),'job',Payload,lambda p,*args:(p.count,args),**kw)

def test_dispatch():
    assert job().dispatch({'count':2})[1]=={'count':2}

def test_coercion():
    assert job().dispatch({'count':'2'})[1]=={'count':2}

def test_strict():
    with pytest.raises(ValidationError):job(strict=True).dispatch({'count':'2'})

def test_schema_default():
    j=JobContract(Q(),'job',StrictPayload,lambda p:p)
    with pytest.raises(ValidationError):j.dispatch({'count':'2'})

def test_handler():
    j=job();assert j.queue.h({'count':3})==(3,())

def test_context():
    j=job(with_context=True);assert j.queue.options['with_context'] and j.queue.h({'count':3},'ctx')==(3,('ctx',))

def test_delay_session():
    s=object();assert job().dispatch({'count':1},delay=3,session=s)[2]=={'delay':3,'session':s}

def test_invalid_delay():
    with pytest.raises(ValueError):job().dispatch({'count':1},delay=True)

def test_invalid_name():
    with pytest.raises(ValueError):JobContract(Q(),'bad name',Payload,lambda p:p)

def test_invalid_strict():
    with pytest.raises(ValueError):job(strict=1)
