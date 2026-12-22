import pytest
from pyweb.database import Database
from pyweb.notification_read_state import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
@pytest.fixture
def store():
    db=Database("sqlite://");InboxReadRow.__table__.create(db.engine)
    s=InboxReadStore(db);s.create("u","a",T);s.create("v","a",T)
    yield s;db.engine.dispose()
def allow(*_):return True
def test_selection(store):
    with pytest.raises(ValueError):inbox_selection(store,"u",["a","a"])
def test_auth():
    with pytest.raises(PermissionError):inbox_authorize("u",None,allow)
def test_counts(store):assert inbox_counts(store,"u")=={"total":1,"read":0,"unread":1}
def test_page(store):assert inbox_page(store,"u")["data"][0]["notification_id"]=="a"
def test_authorized_page(store):assert inbox_authorized_page(store,"u",actor=1,authorize=allow)["next"] is None
def test_unread(store):store.mark_read("u","a",T);assert inbox_mark_unread_many(store,"u",["a"])==1
def test_exact(store):
    with pytest.raises(LookupError):inbox_mark_exact(store,"u",["a","missing"],T)
    assert store.unread_count("u")==1
def test_mark(store):assert inbox_authorized_mark(store,"u",["a"],T,actor=1,authorize=allow)==1
def test_delete(store):store.mark_read("u","a",T);assert inbox_delete_read(store,"u",["a"],actor=1,authorize=allow,confirmed=True)==1 and store.get("v","a") is not None
def test_readiness(store):assert inbox_readiness(store,"u",actor=1,authorize=allow)["total"]==1
