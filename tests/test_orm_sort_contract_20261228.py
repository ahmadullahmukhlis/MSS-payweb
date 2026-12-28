import pytest
from sqlalchemy import table,column,select
from pyweb import orm_query_sort_application as m

t=table("items",column("id"),column("name"))
cols={"id":t.c.id,"name":t.c.name}

@pytest.mark.parametrize("rows",["id",{"id":True},None,[("id",)],["id"],[("id",1)]])
def test_invalid_inventory_rejected(rows):
    with pytest.raises(ValueError):m.sort_inventory(cols,rows)
    with pytest.raises(ValueError):m.apply_sort(select(t),cols,rows)

def test_inventory_is_immutable_snapshot():
    rows=[["id",False]]
    snapshot=m.sort_inventory(cols,rows)
    rows[0][1]=True
    assert snapshot==(("id",False),)

def test_tie_breakers_follow_null_policy():
    statement=m.apply_sort(select(t),cols,[("name",True)],tie_breaker="id",nulls="last")
    assert "items.name DESC NULLS LAST, items.id ASC NULLS LAST" in str(statement)

def test_allowed_policy_configuration():
    with pytest.raises(ValueError):m.sort_allowed(cols,[("id",False)],["id","unknown"])
    with pytest.raises(PermissionError):m.sort_allowed(cols,[("id",False)],["name"])

def test_parameter_roundtrip_and_budget():
    assert m.parse_sort(cols,m.sort_to_parameter(cols,[("id",True),("name",False)]))==(("id",True),("name",False))
    for name in ("a,b","-id","x"*1025):
        with pytest.raises(ValueError):m.sort_to_parameter({name:t.c.id},[(name,False)])

def test_append_preserves_existing_ordering():
    statement=m.append_sort(select(t).order_by(t.c.id),cols,[("name",True)],nulls="first")
    assert "ORDER BY items.id, items.name DESC NULLS FIRST" in str(statement)
