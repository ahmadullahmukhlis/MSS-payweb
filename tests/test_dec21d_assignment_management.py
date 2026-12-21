from pyweb.persistent_feature_assignments import Assignments

def test_defined():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.defined('a','u')

def test_subject_count():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.subject_count('a',enabled=True)==1

def test_feature_count():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.feature_count('u')==2

def test_subjects():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.subjects('a')==('u',)

def test_clear_subject():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.clear_subject('u')==2

def test_clear_feature():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.clear_feature('a')==1

def test_compare_and_set():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.compare_and_set('a','u',True,False) and not a.enabled('a','u')

def test_enabled_features():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.enabled_features('u')==('a',)

def test_disabled_features():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.disabled_features('u')==('b',)

def test_missing():
    from pyweb.database import Database
    from pyweb.persistent_feature_assignments import FeatureAssignment
    db=Database('sqlite://')
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many('u',{'a':True,'b':False})
    assert a.missing('u',['a','c'])==('c',)
