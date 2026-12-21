from datetime import datetime,timedelta,timezone
from pyweb.event_delivery_attempt import DeliveryAttempt
from pyweb.event_delivery_attempt import attempt_document, attempt_from_document, attempt_terminal, attempt_remaining, attempt_next, attempt_history, attempt_history_report, attempt_due, attempt_schedule, attempt_dispatch

def test_attempt_document():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_document(a)['attempt']==1


def test_attempt_from_document():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_from_document(attempt_document(a))==a


def test_attempt_terminal():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_terminal(a,1)


def test_attempt_remaining():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_remaining(a,3)==2


def test_attempt_next():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_next(a,now).attempt==2


def test_attempt_history():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_history([a])==(a,)


def test_attempt_history_report():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_history_report([a])['attempts']==1


def test_attempt_due():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_due(a,now+timedelta(seconds=1))


def test_attempt_schedule():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_schedule(a,deadline=now) is None


def test_attempt_dispatch():
    now=datetime(2026,1,1,tzinfo=timezone.utc);a=DeliveryAttempt(1,now,False)
    assert attempt_dispatch(a,now+timedelta(seconds=2),lambda n:n)==2
