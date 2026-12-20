import pytest
from sqlalchemy import select,literal,union_all,create_engine
from pyweb.orm_query_group_counts import group_counts
def test_groups():
    q=union_all(*(select(literal(x).label("kind")) for x in ("a","a","b")))
    with create_engine("sqlite://").connect() as c:
        assert dict(c.execute(group_counts(q,["kind"])).tuples().all())=={"a":2,"b":1}
    with pytest.raises(ValueError): group_counts(q,[])
    with pytest.raises(ValueError): group_counts(q,["missing"])
    with pytest.raises(ValueError): group_counts(q,["kind","kind"])
    assert "GROUP BY" in str(group_counts(q,["kind"]))
