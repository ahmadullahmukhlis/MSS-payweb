from pyweb.queue_job_priority_policy import PriorityPolicy
import pytest
p=PriorityPolicy()
jobs=[{'id':1,'priority':20},{'id':2,'priority':90},{'id':3},{'id':4,'priority':90}]

def test_below():
    assert [j['id'] for j in p.below(jobs,50)]==[1]

def test_between():
    assert [j['id'] for j in p.between(jobs,30,80)]==[3]

def test_priority_counts():
    assert p.priority_counts(jobs)=={90:2,50:1,20:1}

def test_highest():
    assert p.highest(jobs)['id']==2

def test_lowest():
    assert p.lowest(jobs)['id']==1

def test_compare():
    assert p.compare(90,20)==1

def test_partition():
    assert len(p.partition(jobs,50)['eligible'])==3

def test_reprioritize():
    assert p.reprioritize(jobs[0],70)=={'id':1,'priority':70} and jobs[0]['priority']==20

def test_bounded_selection():
    assert [j['id'] for j in p.bounded_selection(jobs,1,minimum=80)]==[2]

def test_selection_report():
    assert p.selection_report(jobs,2)['counts']=={90:2}

def test_invalid_range():
    with pytest.raises(ValueError): p.between(jobs,80,20)
