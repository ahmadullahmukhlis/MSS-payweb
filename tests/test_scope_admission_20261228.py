import pytest
from sqlalchemy import select,table,column
from pyweb import orm_query_conditional_scopes as m
t=table("scopes",column("tenant"),column("id"))
q=select(t)

def test_registry_preflight():
    with pytest.raises(ValueError):m.apply_scopes(q,{"ok":lambda s,v:s,"bad":None},{"ok":1})

def test_async_preflight_before_any_scope():
    async def late(s,v):return s
    with pytest.raises(TypeError):m.apply_scopes(q,{"first":lambda *_:pytest.fail("not preflighted"),"late":late},{"first":1,"late":2})

def test_scope_values_snapshot():
    source={"a":[1],"b":[2]}
    def first(s,v):
        source["b"].append(3)
        return s
    def second(s,v):
        assert v==[2]
        return s
    m.apply_scopes(q,{"a":first,"b":second},source)
    assert source["b"]==[2,3]

def test_rule_mutations_do_not_change_applied_values():
    def validate(v):v.append(9);return True
    assert m.scope_validate_values({"a":lambda s,v:s},{"a":[1]},{"a":validate})=={"a":[1]}

def test_conditional_requires_boolean():
    with pytest.raises(TypeError):m.scope_when(lambda _:1,lambda s,v:s)(q,1)

def test_mandatory_scope_cannot_be_overridden():
    registry={"tenant":lambda s,v:s.where(t.c.tenant==v),"id":lambda s,v:s.where(t.c.id==v)}
    with pytest.raises(PermissionError):m.scope_apply_required(q,registry,{"tenant":9},required={"tenant":1},actor=1,authorize=lambda *_:True)
    stmt=m.scope_apply_required(q,registry,{"id":3},required={"tenant":1},actor=1,authorize=lambda *_:True)
    assert "tenant" in str(stmt.whereclause) and "AND" in str(stmt.whereclause)
