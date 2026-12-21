
from pyweb.notification_payload_budget import decode_notification, notification_bytes, notification_digest, notification_document, notification_open_document, notification_project, notification_merge, notification_batch_encode, notification_batch_decode, notification_budget_report

def test_decode_notification():
    assert decode_notification(b'{"x":1}')=={'x':1}


def test_notification_bytes():
    assert notification_bytes({'x':1})==7


def test_notification_digest():
    assert notification_digest({'x':1,'y':2})==notification_digest({'y':2,'x':1})


def test_notification_document():
    assert decode_notification(notification_document({'x':1}))['version']==1


def test_notification_open_document():
    assert notification_open_document(notification_document({'x':1}))=={'x':1}


def test_notification_project():
    assert notification_project({'x':1,'y':2},['x'])=={'x':1}


def test_notification_merge():
    assert notification_merge({'x':1},{'x':2})=={'x':2}


def test_notification_batch_encode():
    assert notification_batch_encode([{'x':1}])==(b'{"x":1}',)


def test_notification_batch_decode():
    assert notification_batch_decode([b'{"x":1}'])==({'x':1},)


def test_notification_budget_report():
    assert notification_budget_report({'x':1},maximum=10)=={'bytes':7,'remaining':3}
