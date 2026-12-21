from pyweb.advanced import Flags

def test_defined():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.defined('b') and not f.defined('c')

def test_all():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.all()=={'a':True,'b':False}

def test_enabled_names():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.enabled_names()==('a',)

def test_disabled_names():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.disabled_names()==('b',)

def test_count():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.count()==2 and f.count(enabled=True)==1

def test_all_active():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.all_active(['a']) and not f.all_active(['a','b'])

def test_any_active():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.any_active(['a','b'])

def test_enable():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.enable('b','c')==2 and f.active('b')

def test_disable():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.disable('a')==1 and not f.active('a')

def test_compare_and_set():
    from pyweb.database import Database
    from pyweb.advanced import Flag
    db=Database('sqlite://')
    Flag.__table__.create(db.engine)
    f=Flags(db)
    f.set_many({'a':True,'b':False})
    assert f.compare_and_set('a',True,False) and not f.active('a')
