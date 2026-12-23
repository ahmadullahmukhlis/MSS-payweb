from pyweb.orm_relationship_group_loader import *
ROWS=[{"parent":1,"id":10},{"parent":1,"id":11},{"parent":2,"id":12}]

def test_related_counts():
    assert related_counts(ROWS,[1,2,3],foreign_key="parent")=={1:2,2:1,3:0}

def test_related_one():
    assert related_one(ROWS,[2,3],foreign_key="parent")=={2:ROWS[2],3:None}

def test_related_required():
    assert len(related_required(ROWS,[1],foreign_key="parent")[1])==2

def test_related_project():
    assert related_project(ROWS,[1],foreign_key="parent",fields=["id"])=={1:({"id":10},{"id":11})}

def test_related_ordered():
    assert related_ordered(ROWS,[1],foreign_key="parent",order_key="id",descending=True)[1][0]["id"]==11

def test_related_limited():
    assert len(related_limited(ROWS,[1],foreign_key="parent",per_parent=1)[1])==1

def test_related_filter():
    assert related_filter(ROWS,[1],foreign_key="parent",predicate=lambda r:r["id"]==11)=={1:(ROWS[1],)}

def test_related_aggregate():
    assert related_aggregate(ROWS,[1,3],foreign_key="parent",field="id")=={1:21,3:0}

def test_related_missing_parents():
    assert related_missing_parents(ROWS,[1,3],foreign_key="parent")== (3,)

def test_related_cardinality_report():
    assert related_cardinality_report(ROWS,[1,2,3],foreign_key="parent")["multiple"]==(1,)
