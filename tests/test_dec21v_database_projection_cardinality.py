import pytest
from pyweb import database_projection_cardinality as m
@pytest.fixture(autouse=True)
def rows(monkeypatch):
    monkeypatch.setattr(m,"checked_projection",lambda *a,**k:[{"id":1,"group":"a"},{"id":None,"group":"a"}])
def test_groups(): assert len(m.projection_groups(None,["id","group"],key="group")["a"])==2
def test_counts(): assert m.projection_group_counts(None,["group"],key="group")=={"a":2}
def test_required():
    with pytest.raises(m.CardinalityError): m.projection_require_groups(None,["group"],key="group",required=["b"])
def test_sizes():
    with pytest.raises(m.CardinalityError): m.projection_require_group_sizes(None,["group"],key="group",group_maximum=1)
def test_partition(): assert len(m.projection_partition(None,["id"],lambda r:r["id"] is None)[0])==1
def test_predicate():
    with pytest.raises(m.CardinalityError): m.projection_require_predicate(None,["id"],lambda r:r["id"] is not None)
def test_distinct(): assert m.projection_distinct_values(None,"group")==("a",)
def test_values(): assert m.projection_require_values(None,"group",["a"])==("a",)
def test_nulls(): assert m.projection_count_nulls(None,["id"])=={"id":1}
def test_report(): assert m.projection_group_report(None,["group"],key="group")["count"]==2
