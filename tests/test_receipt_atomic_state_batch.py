import pytest
from pyweb.database import Database
from pyweb.durable_notification_receipts import (
    Receipts,DeliveryReceipt,receipt_transition_plan,preview_receipt_transitions,
    transition_receipts_atomic,receipt_snapshot,
)

@pytest.fixture
def service():
    db=Database("sqlite://")
    DeliveryReceipt.__table__.create(db.engine)
    receipts=Receipts(db)
    receipts.register_many({"a":"mail","b":"sms"})
    yield receipts
    db.engine.dispose()

def apply(service,changes,**options):
    return transition_receipts_atomic(service,changes,**{"actor":1,"authorize":lambda *a:True,"confirmed":True,"now":100,**options})

def test_atomic_batch(service):
    assert apply(service,[("a","pending","accepted"),("b","pending","failed")])
    assert service.get("a")["updated"]==service.get("b")["updated"]==100

def test_conflict_rollback(service):
    assert not apply(service,[("a","pending","accepted"),("b","failed","pending")])
    assert service.state("a")=="pending"

def test_missing_rollback(service):
    assert not apply(service,[("a","pending","accepted"),("z","pending","failed")])
    assert service.state("a")=="pending"

def test_authorization_preflight(service):
    with pytest.raises(PermissionError):
        apply(service,[("a","pending","accepted"),("b","pending","failed")],authorize=lambda actor,i,*args:i=="a")
    assert service.state("a")=="pending"

def test_confirmation(service):
    with pytest.raises(PermissionError):apply(service,[("a","pending","accepted")],confirmed=1)

def test_duplicate_validation(service):
    with pytest.raises(ValueError):apply(service,[("a","pending","accepted"),("a","pending","failed")])

def test_transition_validation(service):
    with pytest.raises(ValueError):apply(service,[("a","pending","delivered")])

def test_preview_no_mutation(service):
    result=preview_receipt_transitions(service,[("a","pending","accepted"),("z","pending","failed")],actor=1,authorize=lambda *a:True)
    assert not result["ready"] and result["changes"][1]["current"] is None
    assert service.state("a")=="pending"

def test_deterministic_order():
    assert receipt_transition_plan([("b","pending","accepted"),("a","pending","failed")])[0][0]=="a"

def test_async_sync_policy_rejected(service):
    async def policy(*a):return True
    with pytest.raises(TypeError):receipt_snapshot(service,"a",actor=1,authorize=policy)
    with pytest.raises(ValueError):apply(service,[("a","pending","accepted")],now=True)
