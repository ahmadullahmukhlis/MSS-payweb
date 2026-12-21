from pyweb.queue_supervision import WorkerRegistry

def test_get():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.get(a)['state']=='idle'

def test_exists():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.exists(a) and not w.exists('c'*32)

def test_active():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.active(a)

def test_pause_many():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.pause_many([a,b])==2 and w.get(a)['pause_requested']

def test_resume():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.pause(a) and w.resume(a) and not w.get(a)['pause_requested']

def test_requested_pause_count():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.pause(a) and w.requested_pause_count()==1

def test_state_count():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.state_count('idle')==2

def test_page():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.page(limit=1)['next_after']==a

def test_stale_ids():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.stale_ids()==()

def test_prune_stopped():
    from pyweb.database import Database
    from pyweb.queue_supervision import Worker
    db=Database('sqlite://');Worker.__table__.create(db.engine)
    w=WorkerRegistry(db);a='a'*32;b='b'*32;w.start(a);w.start(b)
    assert w.prune_stopped()==0
