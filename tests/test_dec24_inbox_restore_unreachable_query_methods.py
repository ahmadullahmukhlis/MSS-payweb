from datetime import datetime,timezone,timedelta
import pytest
from pyweb.database import Database
from pyweb.notification_read_state import InboxReadStore,InboxReadRow

@pytest.fixture
def store(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"inbox.db"))
    InboxReadRow.__table__.create(db.engine)
    store=InboxReadStore(db)
    stamp=datetime(2026,1,1,tzinfo=timezone.utc)
    for recipient,ids in (("alice",["a","b","c"]),("bob",["a"])):
        for identity in ids:store.create(recipient,identity,stamp)
    yield store,stamp
    db.engine.dispose()

def test_real_inbox_query_methods(store):
    svc,stamp=store
    policy=dict(actor=1,authorize=lambda a,r:r=="alice")
    assert svc.validate_selection("alice",["a","b"])==("a","b")
    assert svc.authorize_recipient("alice",**policy)=="alice"
    assert svc.authorized_mark_many("alice",["a","b"],stamp,**policy)==2
    assert svc.read_count("alice")==2
    assert svc.read_page("alice",limit=1)=={"ids":("a",),"next":"a"}
    assert svc.authorized_read_page("alice",after="a",**policy)=={"ids":("b",),"next":None}
    assert svc.inbox_counts("alice")=={"unread":1,"read":2,"total":3}
    assert svc.authorized_counts("alice",**policy)["total"]==3
    assert svc.mark_unread_many("alice",["a"])==1
    assert svc.authorized_mark_unread_many("alice",["b"],**policy)==1
    assert svc.unread_count("alice")==3
    assert svc.unread_count("bob")==1

def test_authorized_selection_is_frozen(store):
    svc,stamp=store
    ids=["a"]
    def permit(*args):
        ids.append("b")
        return True
    assert svc.authorized_mark_many("alice",ids,stamp,actor=1,authorize=permit)==1
    assert svc.get("alice","b").unread
    with pytest.raises(PermissionError):
        svc.authorized_read_page("bob",actor=1,authorize=lambda a,r:r=="alice")
    with pytest.raises(ValueError):svc.validate_selection("alice",[[]])
