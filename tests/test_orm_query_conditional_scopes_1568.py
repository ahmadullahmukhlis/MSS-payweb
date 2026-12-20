import pytest
from sqlalchemy import select,table,column
from pyweb.orm_query_conditional_scopes import apply_scopes

def test_scopes():
    t=table("items",column("id"),column("active"))
    q=select(t)
    registry={"active":lambda s,v:s.where(t.c.active==v),"minimum":lambda s,v:s.where(t.c.id>=v)}
    assert apply_scopes(q,registry,{}) is q
    assert "items.active" in str(apply_scopes(q,registry,{"active":True}).whereclause)
    assert "AND" in str(apply_scopes(q,registry,{"active":True,"minimum":3}).whereclause)
    with pytest.raises(ValueError): apply_scopes(q,registry,{"unknown":True})
    with pytest.raises(ValueError): apply_scopes(q,registry,{"active":True,"minimum":3},maximum=1)
    with pytest.raises(TypeError): apply_scopes(q,{"bad":lambda s,v:None},{"bad":1})
