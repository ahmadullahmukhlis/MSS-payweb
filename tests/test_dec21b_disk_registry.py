from pyweb.disks import Disks

def test_default_name():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.default_name() == 'local'

def test_has():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.has('local') == True

def test_resolved():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.resolved('local') == False

def test_set_default():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.set_default('other').default_name() == 'other'

def test_register_if_missing():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.register_if_missing('local',lambda:None) == False

def test_forget():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.forget('local') == False

def test_unregister():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.unregister('other') == True

def test_resolved_names():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.resolved_names() == ()

def test_unresolved_names():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.unresolved_names() == ('local','other')

def test_disk_many():
    disks=Disks()
    disks.register('local',lambda:None)
    disks.register('other',lambda:None)
    assert disks.disk_many([]) == {}
