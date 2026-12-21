from datetime import datetime,timezone,timedelta
from pyweb import event_delivery_attempt as e
T=datetime(2026,1,1,tzinfo=timezone.utc)
A=e.DeliveryAttempt(1,T,False)
B=e.DeliveryAttempt(2,T+timedelta(seconds=3),True)
def test_first(): assert e.attempt_first([A,B])==A
def test_last(): assert e.attempt_last([A,B])==B
def test_failures(): assert e.attempt_failures([A,B])==(A,)
def test_intervals(): assert e.attempt_intervals([A,B])==(3,)
def test_documents(): assert e.attempt_history_documents([A])==(e.attempt_document(A),)
def test_from_documents(): assert e.attempt_history_from_documents([e.attempt_document(A)])==(A,)
def test_delay(): assert e.attempt_retry_delay(A)==1 and e.attempt_retry_delay(B) is None
def test_report(): assert e.attempt_retry_report(A,T+timedelta(seconds=2))["due"]
def test_append(): assert e.attempt_history_append([A],B.attempted_at,succeeded=True)==(A,B)
def test_retry_history(): assert e.attempt_retry_history([A,B],T)["retry_at"] is None
