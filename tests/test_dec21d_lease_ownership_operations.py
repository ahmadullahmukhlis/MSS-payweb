from pyweb.distributed import Leases

def test_locked():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.locked('a') and not l.locked('b')

def test_locked_many():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.locked_many(['a','b'])=={'a':True,'b':False}

def test_active_count():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.active_count()==1

def test_expired_count():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.expired_count()==0

def test_remaining():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert 0<l.remaining('a')<=60

def test_acquire_many():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.acquire_many(['b','a'],60) is None and not l.locked('b')

def test_release_many():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.release_many({'a':owner})==1 and not l.locked('a')

def test_renew_many():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.renew_many({'a':owner},90)=={'a':True}

def test_prune_batch():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.prune_batch()==0

def test_run_if_acquired():
    from pyweb.database import Database
    from pyweb.distributed import Lease
    db=Database('sqlite://');Lease.__table__.create(db.engine)
    l=Leases(db);owner=l.acquire('a',60)
    assert l.run_if_acquired('b',60,lambda owner:42)==(True,42) and not l.locked('b')
