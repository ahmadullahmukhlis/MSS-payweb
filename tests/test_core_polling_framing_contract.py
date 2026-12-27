import pytest
import httpx
from contextlib import contextmanager
from pyweb.http_conditional_polling import ConditionalPoller,PollSnapshot,validate_poll_length
class Service:
    def __init__(self,status,headers,body):self.response=httpx.Response(status,headers=headers);self.body=body
    def without_conditionals(self):return self
    def without_retry(self):return self
    def if_none_match(self,tag):return self
    @contextmanager
    def stream(self,*args,**kwargs):yield self.response,iter([self.body])
@pytest.mark.parametrize("values",[["1","1"],["+1"],["2"],["１"]])
def test_length_invalid(values):
    with pytest.raises(ValueError):validate_poll_length(values,1)
def test_length_valid():assert validate_poll_length(["1"],1)==1
def test_query_controls():
    with pytest.raises(ValueError):ConditionalPoller(None,"/x",params=[("a","b\n")])
def test_query_budget():
    with pytest.raises(ValueError):ConditionalPoller(None,"/x",params=[("a","x"*2048)]*5)
def test_304_body():
    p=ConditionalPoller(Service(304,{},b"x"),"/x");p.restore(PollSnapshot('"a"',b"a"))
    with pytest.raises(ValueError):p.poll()
def test_strong_tag():
    p=ConditionalPoller(Service(200,{"etag":'"a"'},b"b"),"/x");p.restore(PollSnapshot('"a"',b"a"))
    with pytest.raises(ValueError):p.poll()
    assert p.snapshot.body==b"a"
def test_weak_tag():
    p=ConditionalPoller(Service(200,{"etag":'W/"a"'},b"b"),"/x");p.restore(PollSnapshot('W/"a"',b"a"))
    assert p.poll()[0] is True
