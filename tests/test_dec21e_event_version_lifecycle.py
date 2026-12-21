from pyweb.event_schema_versions import EventSchemaVersions

def test_events():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.events()==('order',)

def test_has():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.has('order',1)

def test_unregister():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.unregister('order',1) and not s.has('order',1)

def test_forget():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.forget('order')==1

def test_clear():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.clear()==1

def test_catalog():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.catalog()=={'order':(1,)}

def test_missing_steps():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.missing_steps('order',1,3)==(2,)

def test_reachable_version():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.reachable_version('order',1)==2

def test_upgrade_latest():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.upgrade_latest('order',{},1)=={'version':2,'payload':{'v':2}}

def test_register_chain():
    s=EventSchemaVersions();f=lambda p:{**p,'v':2};s.register('order',1,f)
    assert s.register_chain('order',2,[lambda p:p]) is None and s.can_upgrade('order',1,3)
