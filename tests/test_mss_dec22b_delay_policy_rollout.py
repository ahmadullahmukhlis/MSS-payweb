from pyweb import queue_named_delay_policy as m
rules={'a':m.JobDelay(1,10),'b':m.JobDelay(2,5)}

def test_delay_registry_digest():
    assert len(m.delay_registry_digest(rules))==64

def test_delay_registry_verify():
    assert m.delay_registry_verify(rules,m.delay_registry_digest(rules))==rules

def test_delay_require_restriction():
    assert m.delay_require_restriction(rules,{'a':m.JobDelay(2,4)})=={'a':m.JobDelay(2,4)}

def test_delay_plan_slack():
    assert m.delay_plan_slack(rules,{'a':3})=={'a':7}

def test_delay_plan_total():
    assert m.delay_plan_total(rules,{'a':3,'b':4})==7

def test_delay_plan_budget():
    assert m.delay_plan_budget(rules,{'a':3},4)=={'a':3}

def test_delay_registry_select():
    assert m.delay_registry_select(rules,['a'])=={'a':rules['a']}

def test_delay_registry_common():
    assert m.delay_registry_common(rules,{'a':m.JobDelay(3,11)})=={'a':m.JobDelay(3,10)}

def test_delay_plan_order():
    assert m.delay_plan_order(rules,{'a':3,'b':2})==('b','a')

def test_delay_release_gate():
    assert m.delay_release_gate(rules,{'a':m.JobDelay(2,4)},{'a':3})=={'a':3}
