from pyweb.mail_delivery_receipt import DeliveryReceipt

def test_accepted_count():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.accepted_count()==1

def test_refused_count():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.refused_count()==1

def test_acceptance_ratio():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.acceptance_ratio()==.5

def test_status_for():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.status_for('b@example.com')=='refused'

def test_require_complete():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert DeliveryReceipt('m',('a',),(),t).require_complete().complete

def test_retry_recipients():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.retry_recipients()==('b@example.com',)

def test_merge_retry():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.merge_retry(DeliveryReceipt('m',('b@example.com',),(),t)).complete

def test_select():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.select(['a@example.com']).complete

def test_to_document():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert r.to_document()['refused']==['b@example.com']

def test_from_document():
    from datetime import datetime,timezone
    t=datetime(2026,1,1,tzinfo=timezone.utc);r=DeliveryReceipt('m',('a@example.com',),('b@example.com',),t)
    assert DeliveryReceipt.from_document(r.to_document())==r
