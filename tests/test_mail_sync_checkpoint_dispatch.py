import pytest
from pyweb.mail_recipient_batch_plan import recipient_dispatch_batches,recipient_checkpoint

def test_resume_and_checkpoint():
    recipients=["a@example.org","b@example.org","c@example.org"]
    calls=[]
    checkpoints=[]
    result=recipient_dispatch_batches(recipients,authorize=lambda address:True,dispatch=lambda batch:calls.append(batch),size=1,checkpoint=recipient_checkpoint(recipients,1),on_checkpoint=checkpoints.append)
    assert calls==[("b@example.org",),("c@example.org",)]
    assert [row["offset"] for row in checkpoints]==[2,3]
    assert result["checkpoint"]["offset"]==3

def test_all_authorized_before_dispatch():
    calls=[]
    with pytest.raises(PermissionError):
        recipient_dispatch_batches(["a@example.org","b@example.org"],authorize=lambda address:address.startswith("a"),dispatch=calls.append,size=1)
    assert not calls
