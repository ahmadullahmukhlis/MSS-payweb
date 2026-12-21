from pyweb.durable_notification_receipts import Receipts

def test_register_many():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.register_many({'c':'mail'})==1

def test_get_many():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert tuple(r.get_many(['a','missing']))==('a',)

def test_exists():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.exists('a')

def test_state():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.state('a')=='pending'

def test_accept():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.accept('a') and r.state('a')=='accepted'

def test_deliver():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.accept('a') and r.deliver('a')

def test_retry():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.transition('a','pending','failed') and r.retry('a')

def test_count():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.count(channel='mail',status='pending')==1

def test_page():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.page(limit=1)['next_after']=='a'

def test_prune_delivered():
    from pyweb.database import Database
    from pyweb.durable_notification_receipts import DeliveryReceipt
    db=Database('sqlite://');DeliveryReceipt.__table__.create(db.engine)
    r=Receipts(db);r.register('a','mail');r.register('b','sms')
    assert r.prune_delivered(before=2**31)==0
