from pyweb.queue_job_priority_policy import PriorityPolicy

def test_clamp():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert p.clamp(200)==100

def test_increase():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert p.increase(99,5)==100

def test_decrease():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert p.decrease(1,5)==0

def test_normalized():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert p.normalized(25)==.25

def test_select():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert [j['id'] for j in p.select(jobs,2)]==['b','c']

def test_groups():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert tuple(p.groups(jobs))==(90,10)

def test_at_least():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert len(p.at_least(jobs,90))==2

def test_with_default():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert p.with_default(10).resolve()==10

def test_as_dict():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert p.as_dict()['default']==50

def test_from_dict():
    p=PriorityPolicy(0,100,50);jobs=[{'id':'a','priority':10},{'id':'b','priority':90},{'id':'c','priority':90}]
    assert PriorityPolicy.from_dict(p.as_dict())==p
