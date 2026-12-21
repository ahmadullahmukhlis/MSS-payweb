from pyweb.queue import Queue

def test_count_by_handler():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.count_by_handler()=={'a':1}

def test_count_by_state():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.count_by_state()=={'pending':1}

def test_unregistered_job_count():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.unregistered_job_count()==0

def test_grouped_job_count():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.grouped_job_count()==0

def test_standalone_job_count():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.standalone_job_count()==1

def test_job_available_at():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert isinstance(q.job_available_at(ident),int)

def test_failed_ids():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.failed_ids()==()

def test_pending_ids():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.pending_ids()==(ident,)

def test_attempt_histogram():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.attempt_histogram()=={0:1}

def test_dispatch_if():
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database('sqlite://');Job.__table__.create(db.engine)
    q=Queue(db);q.register('a',lambda p:None)
    ident=q.dispatch('a',{})
    assert q.dispatch_if(False,'a') is None and q.standalone_job_count()==1
