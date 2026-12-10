from pyweb.database import Database
from pyweb.billing import BillingEvent
from pyweb.billing_webhook_event_inventory import event_inventory
def test_inventory():
    db=Database("sqlite://")
    BillingEvent.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([BillingEvent(id="evt_a",kind="invoice.paid",created=1),BillingEvent(id="evt_b",kind="invoice.paid",created=2)])
    first=event_inventory(db,limit=1,kind="invoice.paid")
    assert first["next_cursor"]=="evt_a"
    assert event_inventory(db,after=first["next_cursor"])["items"][0]["id"]=="evt_b"
