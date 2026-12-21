from pyweb.storage_disk_registry_provider import StorageDisks

def test_count():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.count()==2

def test_catalog():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.catalog()['local']['default']

def test_disk_many():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.disk_many(['backup'])=={'backup':backup}

def test_replace_disk():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.replace_disk('backup',local).disk('backup') is local

def test_with_disks():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.with_disks({'archive':backup}).has('archive')

def test_without_disks():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.without_disks(['backup']).names()==('local',)

def test_missing_capabilities():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.missing_capabilities('backup','put')==('put',)

def test_first_capable():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.first_capable('put') is local

def test_merge():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.merge(StorageDisks({'archive':backup},default='archive')).count()==3

def test_capability_matrix():
    from unittest.mock import Mock
    local=Mock(spec=['get','put','delete']);backup=Mock(spec=['get'])
    r=StorageDisks({'local':local,'backup':backup})
    assert r.capability_matrix('get','put')['backup']=={'get':True,'put':False}
