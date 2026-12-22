from pyweb import queue_job_dependency_graph as m
import pytest
g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
dur={'a':2,'b':3,'c':4,'d':1}

def test_schedule_earliest_times():
    assert m.schedule_earliest_times(g,dur)['d']=={'start':6,'finish':7}

def test_schedule_latest_times():
    assert m.schedule_latest_times(g,dur)['b']=={'start':3,'finish':6}

def test_schedule_job_slack():
    assert m.schedule_job_slack(g,dur)=={'a':0,'b':1,'c':0,'d':0}

def test_schedule_critical_jobs():
    assert m.schedule_critical_jobs(g,dur)==('a','c','d')

def test_schedule_parallel_peak():
    assert m.schedule_parallel_peak(g,dur)==2

def test_schedule_total_work():
    assert m.schedule_total_work(g,dur)==10

def test_schedule_deadline_feasible():
    assert not m.schedule_deadline_feasible(g,dur,6)

def test_schedule_parallel_plan():
    assert m.schedule_parallel_plan(g,dur)[-1]['finish']==7

def test_schedule_capacity_lower_bound():
    assert m.schedule_capacity_lower_bound(g,dur,1)==10

def test_schedule_dependency_report():
    assert m.schedule_dependency_report(g,dur)['peak']==2

def test_infeasible_deadline():
    with pytest.raises(ValueError): m.schedule_latest_times(g,dur,deadline=6)
