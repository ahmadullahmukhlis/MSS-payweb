from pyweb.distributed import BroadcastBus

def test_channel_count():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.channel_count('news')==2

def test_latest_id():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.latest_id('news')==second

def test_earliest_id():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.earliest_id('news')==first

def test_has_after():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.has_after('news',first) and not b.has_after('news',second)

def test_poll_page():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.poll_page('news',limit=1)['next_cursor']==first

def test_publish_many():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert len(b.publish_many('news',[1,2]))==2 and b.channel_count('news')==4

def test_poll_latest():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.poll_latest('news',limit=1)[0]['id']==second

def test_channel_counts():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.channel_counts(['news','other','empty'])=={'news':2,'other':1,'empty':0}

def test_prune_channel():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.prune_channel('news')==0

def test_delete_through():
    from pyweb.database import Database
    from pyweb.distributed import Broadcast
    db=Database('sqlite://');Broadcast.__table__.create(db.engine)
    b=BroadcastBus(db)
    first=b.publish('news',{'value':1});second=b.publish('news',{'value':2});third=b.publish('other',3)
    assert b.delete_through('news',first)==1 and b.channel_count('news')==1
