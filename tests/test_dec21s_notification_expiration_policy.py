from datetime import datetime,timezone,timedelta
from pyweb import notification_expiration_policy as n
T=datetime(2026,1,1,tzinfo=timezone.utc)
def expiry(seconds=10): return n.NotificationExpiry(T,timedelta(seconds=seconds))
def test_remaining(): assert n.expiry_remaining_seconds(expiry(),T)==10
def test_age(): assert n.expiry_age_seconds(expiry(),T+timedelta(seconds=2))==2
def test_fraction(): assert n.expiry_fraction(expiry(),T+timedelta(seconds=5))==.5
def test_latest(): assert n.expiry_latest_start(expiry(),timedelta(seconds=10)) is None
def test_slack(): assert n.expiry_slack(expiry(),T,timedelta(seconds=2))==8
def test_batch(): assert n.expiry_estimated_batch({"a":expiry()},{"a":timedelta(seconds=10)},T)=={"a":None}
def test_order(): assert n.expiry_estimated_order({"a":expiry(),"b":expiry()},{"a":timedelta(seconds=1),"b":timedelta(seconds=3)},T)==("b","a")
def test_next(): assert n.expiry_next_delivery({"a":expiry()},{"a":timedelta(seconds=1)},T)==T
def test_documents(): assert n.expiry_batch_documents({"a":expiry()})=={"a":expiry().as_dict()}
def test_from_documents(): assert n.expiry_batch_from_documents({"a":expiry().as_dict()})=={"a":expiry()}
