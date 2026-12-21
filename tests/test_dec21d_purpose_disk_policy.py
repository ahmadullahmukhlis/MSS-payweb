from pyweb.storage_purpose_disk_registry import PurposeDisks

def test_purposes():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.purposes()==('uploads',)

def test_configured():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.configured('uploads')

def test_catalog():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.catalog()=={'uploads':'local'}

def test_fallback_name():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.fallback_name()=='backup'

def test_with_binding():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.with_binding('archive','backup').name('archive')=='backup'

def test_without_binding():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert not p.with_binding('archive','backup').without_binding('archive').configured('archive')

def test_with_fallback():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.with_fallback('local').name('unknown')=='local'

def test_resolve_many():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.resolve_many(['uploads','other'])=={'uploads':'local','other':'backup'}

def test_purposes_for():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.purposes_for('local')==('uploads',)

def test_strict():
    from pyweb.storage_disk_registry_provider import StorageDisks
    from unittest.mock import Mock
    registry=Mock(spec=StorageDisks)
    registry.disks={'local':object(),'backup':object()}
    p=PurposeDisks(registry,{'uploads':'local'},fallback='backup')
    assert p.strict().fallback_name() is None
