from pyweb import notification_coalescing_plan as m
import pytest
rows=[{'recipient':'a','topic':'x','priority':1,'created':10},{'recipient':'a','topic':'x','priority':2,'created':11},{'recipient':'b','topic':'y','priority':1,'created':12}]

def test_coalesce_ranked():
    assert m.coalesce_ranked(rows)[0]['record']['priority']==2

def test_coalesce_time_windows():
    assert m.coalesce_time_windows(rows,seconds=10)[0][1]==(0,1)

def test_coalesced_window_records():
    assert len(m.coalesced_window_records(rows,seconds=10))==2

def test_coalesce_expired_partition():
    assert len(m.coalesce_expired_partition([{**rows[0],'expires':5}],now=5)['expired'])==1

def test_coalesce_active_ranked():
    assert len(m.coalesce_active_ranked([{**rows[0],'expires':20}],now=10))==1

def test_coalesce_group_budget():
    assert len(m.coalesce_group_budget(rows,maximum_groups=2))==2

def test_coalesce_ranked_authorized():
    assert len(m.coalesce_ranked_authorized(rows,actor=1,authorize=lambda *v:True))==2

def test_coalesce_ranked_dispatch():
    assert m.coalesce_ranked_dispatch(rows,lambda v:v['priority'],actor=1,authorize=lambda *v:True)==(2,1)

def test_coalesce_ranked_report():
    assert m.coalesce_ranked_report(rows)['saved']==1

def test_coalesce_window_report():
    assert m.coalesce_window_report(rows,seconds=10)['largest']==2

