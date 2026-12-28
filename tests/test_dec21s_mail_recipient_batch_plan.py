import pytest
from pyweb import mail_recipient_batch_plan as m
A="a@example.com";B="b@other.example"
def test_domains(): assert m.recipient_domains([A,B])==("example.com","other.example")
def test_difference(): assert m.recipient_difference([A,B],[B])==(A,)
def test_union(): assert m.recipient_union([A],[A,B])==(A,B)
def test_exclude(): assert m.recipient_excluded_domains([A,B],["example.com"])==(B,)
def test_require():
    with pytest.raises(ValueError): m.recipient_require_domains([A,B],["example.com"])
def test_index(): assert m.recipient_batch_index([A,B],size=1)[1]=={"batch":2,"recipients":(B,)}
def test_resume(): assert m.recipient_batch_resume([A,B],1)==((B,),)
def test_plan(): assert m.recipient_authorized_plan([A,B],authorize=lambda x:x==A)=={"allowed":(A,),"denied":(B,)}
def test_dispatch():
    result=m.recipient_dispatch_batches([A,B],authorize=lambda x:True,dispatch=len,size=1)
    assert result=={"results":(1,1),"checkpoint":m.recipient_checkpoint([A,B],2)}
    assert m.recipient_checkpoint_complete([A,B],result["checkpoint"])
    resumed=m.recipient_dispatch_batches([A,B],authorize=lambda x:True,dispatch=lambda x:pytest.fail("already complete"),checkpoint=result["checkpoint"])
    assert resumed=={"results":(),"checkpoint":result["checkpoint"]}
    with pytest.raises(PermissionError): m.recipient_dispatch_batches([A,B],authorize=lambda x:x==A,dispatch=lambda x:pytest.fail("called"))
def test_digest(): assert m.recipient_plan_digest([A,A])==m.recipient_plan_digest([A])
