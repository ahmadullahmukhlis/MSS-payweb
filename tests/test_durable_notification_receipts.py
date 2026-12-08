from pyweb.database import Database
from pyweb.durable_notification_receipts import DeliveryReceipt,Receipts

def test_receipt():
    db=Database("sqlite://")
    DeliveryReceipt.__table__.create(db.engine)
    service=Receipts(db)
    service.register("a","mail")
    assert service.transition("a","pending","accepted")
    assert not service.transition("a","pending","failed")
    assert service.transition("a","accepted","delivered")
    assert service.get("a")["status"]=="delivered"
