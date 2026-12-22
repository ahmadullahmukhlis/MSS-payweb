from pyweb import event_schema_versions as m
def registry():
    r=m.EventSchemaVersions();r.register('a',1,lambda p:{**p,'new':True});return r
doc={'name':'a','version':1,'payload':{'id':1}}

def test_event_target_inventory():
    assert m.event_target_inventory({'a':2})=={'a':2}

def test_event_target_require():
    assert m.event_target_require(doc,{'a':2})==2

def test_event_upgrade_admission_plan():
    assert m.event_upgrade_admission_plan(registry(),[doc],{'a':2})[0]['steps']==(1,)

def test_event_upgrade_step_budget():
    assert len(m.event_upgrade_step_budget(registry(),[doc],{'a':2},max_steps=1))==1

def test_event_upgrade_budgeted():
    assert m.event_upgrade_budgeted(registry(),[doc],{'a':2},max_steps=1)[0]['version']==2

def test_event_upgrade_authorized():
    assert m.event_upgrade_authorized(registry(),[doc],{'a':2},actor=1,authorize=lambda *v:True)[0]['version']==2

def test_event_target_digest():
    assert len(m.event_target_digest({'a':2}))==64

def test_event_target_verify():
    assert m.event_target_verify({'a':2},m.event_target_digest({'a':2}))=={'a':2}

def test_event_target_require_monotonic():
    assert m.event_target_require_monotonic({'a':1},{'a':2})=={'a':2}

def test_event_upgrade_admission_report():
    assert m.event_upgrade_admission_report(registry(),[doc],{'a':2})['steps']==1
