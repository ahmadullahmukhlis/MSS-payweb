import pytest
from pyweb import mail_recipient_batch_plan as m
@pytest.fixture
def rows(): return ["a@example.com","b@example.org","c@example.com"]

def test_recipient_checkpoint(rows):
    assert m.recipient_checkpoint(rows,1)["total"]==3

def test_recipient_validate_checkpoint(rows):
    assert m.recipient_validate_checkpoint(rows,m.recipient_checkpoint(rows))["offset"]==0

def test_recipient_resume_checkpoint(rows):
    assert m.recipient_resume_checkpoint(rows,m.recipient_checkpoint(rows,2))==((rows[2],),)

def test_recipient_checkpoint_advance(rows):
    assert m.recipient_checkpoint_advance(rows,m.recipient_checkpoint(rows),2)["offset"]==2

def test_recipient_checkpoint_complete(rows):
    assert m.recipient_checkpoint_complete(rows,m.recipient_checkpoint(rows,3))

def test_recipient_require_complete(rows):
    assert m.recipient_require_complete(rows,m.recipient_checkpoint(rows,3))

def test_recipient_require_authorized(rows):
    assert m.recipient_require_authorized(rows,lambda v:True)==tuple(rows)

def test_recipient_require_domain_budget(rows):
    assert m.recipient_require_domain_budget(rows,2)==tuple(rows)

def test_recipient_batch_budget(rows):
    assert len(m.recipient_batch_budget(rows,size=2,batches=2))==2

def test_recipient_checkpoint_report(rows):
    assert m.recipient_checkpoint_report(rows,m.recipient_checkpoint(rows,1))["remaining"]==2

def test_inventory_change(rows):
    with pytest.raises(ValueError): m.recipient_resume_checkpoint(rows[::-1],m.recipient_checkpoint(rows))
