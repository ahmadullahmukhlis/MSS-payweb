from pyweb.event_schema_versions import EventSchemaVersions
from pyweb.event_schema_versions import event_version_plan, event_version_require, event_version_document, upgrade_event_document, upgrade_event_batch, upgrade_event_latest, event_migration_handler, event_migration_catalog_diff, event_migration_copy, event_migration_compose

def test_event_version_plan():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_version_plan(r,'order',1,2)['ready']


def test_event_version_require():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_version_require(r,'order',1,2)['steps']==(1,)


def test_event_version_document():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_version_document('order',1,{'x':1})['version']==1


def test_upgrade_event_document():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert upgrade_event_document(r,d,2)['payload']=={'x':2}


def test_upgrade_event_batch():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert upgrade_event_batch(r,[d],{'order':2})[0]['version']==2


def test_upgrade_event_latest():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert upgrade_event_latest(r,d)['version']==2


def test_event_migration_handler():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_migration_handler(r,'order',2,lambda v:v['x'])(d)==2


def test_event_migration_catalog_diff():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_migration_catalog_diff(EventSchemaVersions(),r)['added']==('order',)


def test_event_migration_copy():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_migration_copy(r).catalog()==r.catalog()


def test_event_migration_compose():
    r=EventSchemaVersions();r.register('order',1,lambda v:{'x':v['x']+1});d={'name':'order','version':1,'payload':{'x':1}}
    assert event_migration_compose(r,EventSchemaVersions()).catalog()==r.catalog()
