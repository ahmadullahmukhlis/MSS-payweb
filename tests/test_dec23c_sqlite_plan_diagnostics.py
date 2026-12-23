from pyweb.orm_query_explain_sqlite import *
import pytest
PLAN=[{"id":1,"parent":0,"detail":"SCAN items"},{"id":2,"parent":0,"detail":"SEARCH orders USING COVERING INDEX ix_orders (id=?)"},{"id":3,"parent":0,"detail":"USE TEMP B-TREE FOR ORDER BY"}]

def test_plan_details():
    assert len(plan_details(PLAN))==3

def test_plan_full_scans():
    assert plan_full_scans(PLAN)==("SCAN items",)

def test_plan_index_searches():
    assert len(plan_index_searches(PLAN))==1

def test_plan_covering_indexes():
    assert len(plan_covering_indexes(PLAN))==1

def test_plan_temp_sort():
    assert len(plan_temp_sort(PLAN))==1

def test_plan_index_names():
    assert plan_index_names(PLAN)==("ix_orders",)

def test_plan_summary():
    assert plan_summary(PLAN)["full_scans"]==1

def test_plan_require_indexes():
    assert plan_require_indexes(PLAN,["ix_orders"])["steps"]==3

def test_plan_require_budget():
    assert plan_require_budget(PLAN,max_scans=1,max_sorts=1)["steps"]==3

def test_explain_regression():
    assert explain_regression(PLAN,[])["lost_indexes"]==("ix_orders",)
