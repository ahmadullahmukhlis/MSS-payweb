from pyweb import event_schema_versions as m
import pytest
def registry():
    r=m.EventSchemaVersions();r.register('order',1,lambda row:{**row,'version':2});return r
doc={'name':'order','version':1,'payload':{'id':1}}

def test_event_version_validator():
    assert callable(m.event_version_validator({('order',1):lambda x:True},'order',1))

def test_validate_event_version_payload():
    assert m.validate_event_version_payload(doc,{('order',1):lambda v:True})==doc

def test_event_version_validation_plan():
    assert m.event_version_validation_plan(registry(),doc,2,_validators())['ready']

def test_upgrade_validated_event():
    assert m.upgrade_validated_event(registry(),doc,2,_validators())['payload']['version']==2

def test_upgrade_validated_batch():
    assert len(m.upgrade_validated_batch(registry(),[doc],{'order':2},_validators()))==1

def test_event_migration_validator_report():
    assert m.event_migration_validator_report(registry(),'order',1,2,{})['missing_validators']==(1,2)

def test_event_version_require_target():
    assert m.event_version_require_target(doc,'order',1)==doc

def test_event_version_batch_counts():
    assert m.event_version_batch_counts([doc])=={('order',1):1}

def test_event_version_schema_coverage():
    assert m.event_version_schema_coverage(registry(),{'order':2},_validators())['order']['ready']

def test_validated_migration_handler():
    assert m.validated_migration_handler(registry(),'order',2,_validators(),lambda v:v['version'])(doc)==2

def _validators():
    return {('order',1):lambda v:'id' in v,('order',2):lambda v:v.get('version')==2}
def test_missing_validator_before_transform():
    r=registry()
    with pytest.raises(ValueError): m.upgrade_validated_event(r,doc,2,{('order',1):lambda v:True})
