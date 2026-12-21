from pyweb.disks import Disks

def test_has_all():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.has_all(['local','backup'])

def test_missing_names():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.missing_names(['local','other'])==('other',)

def test_catalog():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.catalog()['local']=={'resolved':False,'default':True}

def test_forget_many():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.disk('local') is not None and d.forget_many(['local','backup'])==1

def test_clear_resolved():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.disk() is not None and d.clear_resolved()==1

def test_count():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.count()==2

def test_default_registered():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.default_registered()

def test_register_many():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.register_many({'archive':factory})==1

def test_require_methods():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.require_methods('local','get') is d.disk('local')

def test_unregister_many():
    from unittest.mock import Mock
    d=Disks()
    def factory(): return Mock()
    d.register('local',factory);d.register('backup',factory)
    assert d.unregister_many(['backup'])==1 and not d.has('backup')
