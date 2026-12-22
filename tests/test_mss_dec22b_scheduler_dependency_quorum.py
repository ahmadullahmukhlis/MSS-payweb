from pyweb import scheduler_dependency_readiness as m
checks={'a':lambda:True,'b':lambda:False}

def test_dependency_quorum_policy():
    assert m.dependency_quorum_policy(checks,1)['minimum']==1

def test_dependency_quorum_report():
    assert m.dependency_quorum_report(checks,1)['ready']

def test_dependency_quorum_require():
    assert m.dependency_quorum_require(checks,1)['count']==1

def test_dependency_quorum_task():
    assert m.dependency_quorum_task(lambda:2,checks,1)()==2

def test_dependency_quorum_deficit():
    assert m.dependency_quorum_deficit(checks,2)==1

def test_dependency_outcome_document():
    assert m.dependency_outcome_document({'a':True})=={'a':True}

def test_dependency_outcome_transition():
    assert m.dependency_outcome_transition({'a':True},{'a':False})['regressed']==('a',)

def test_dependency_outcome_digest():
    assert len(m.dependency_outcome_digest({'a':True}))==64

def test_dependency_outcome_require():
    assert m.dependency_outcome_require({'a':True},['a'])=={'a':True}

def test_dependency_quorum_observe():
    assert m.dependency_quorum_observe(checks,1,lambda v:None)['ready']
