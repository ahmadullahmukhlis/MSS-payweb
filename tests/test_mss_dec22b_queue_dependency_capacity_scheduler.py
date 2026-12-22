from pyweb import queue_job_dependency_graph as m
g={'a':[],'b':[],'c':['a','b']};d={'a':2,'b':3,'c':1}

def test_schedule_bounded_capacity():
    assert m.schedule_bounded_capacity(g,d,capacity=2)['jobs'][-1]['finish']==4

def test_schedule_bounded_validate():
    assert m.schedule_bounded_validate(m.schedule_bounded_capacity(g,d),g,d)['capacity']==1

def test_schedule_bounded_finish():
    assert m.schedule_bounded_finish(m.schedule_bounded_capacity(g,d,capacity=2))==4

def test_schedule_bounded_worker_load():
    assert sum(m.schedule_bounded_worker_load(m.schedule_bounded_capacity(g,d)).values())==6

def test_schedule_bounded_utilization():
    assert m.schedule_bounded_utilization(m.schedule_bounded_capacity(g,d))==1

def test_schedule_bounded_deadline():
    assert m.schedule_bounded_deadline(g,d,4,capacity=1) is None

def test_schedule_bounded_minimum():
    assert m.schedule_bounded_minimum(g,d,4)['capacity']==2

def test_schedule_bounded_report():
    assert m.schedule_bounded_report(m.schedule_bounded_capacity(g,d,capacity=2),g,d)['lower_bound']==4

def test_schedule_bounded_require_deadline():
    assert m.schedule_bounded_require_deadline(m.schedule_bounded_capacity(g,d),g,d,6)['capacity']==1

def test_schedule_bounded_idle():
    assert m.schedule_bounded_idle(m.schedule_bounded_capacity(g,d))=={0:0}
