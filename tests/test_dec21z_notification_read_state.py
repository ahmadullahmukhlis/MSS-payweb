import pytest
from datetime import datetime,timezone,timedelta
from pyweb.database import Database
from pyweb.notification_read_state import *
NOW=datetime(2026,1,1,tzinfo=timezone.utc)
@pytest.fixture
def store():
    db=Database("sqlite://");InboxReadRow.__table__.create(db.engine)
    s=InboxReadStore(db)
    try:yield s
    finally:db.dispose()
def test_identity(store):
    with pytest.raises(ValueError):store.identity("","a")
def test_timestamp(store):
    with pytest.raises(ValueError):store.timestamp(datetime(2026,1,1))
def test_create(store):store.create("a","1",NOW);assert store.unread_count("a")==1
def test_get(store):store.create("a","1",NOW);assert store.get("b","1") is None
def test_mark_read(store):
    store.create("a","1",NOW);assert store.mark_read("a","1",NOW) and not store.mark_read("a","1",NOW)
def test_unread(store):
    store.create("a","1",NOW);store.mark_read("a","1",NOW);assert store.mark_unread("a","1")
def test_count(store):assert store.unread_count("a")==0
def test_page(store):
    for i in ("1","2"):store.create("a",i,NOW)
    assert store.unread_page("a",limit=1)=={"ids":("1",),"next":"1"}
def test_many(store):
    store.create("a","1",NOW);store.create("b","1",NOW);assert store.mark_many("a",["1"],NOW)==1 and store.unread_count("b")==1
def test_auth(store):
    with pytest.raises(PermissionError):store.authorized_page("a",actor=None,authorize=lambda *_:True)
