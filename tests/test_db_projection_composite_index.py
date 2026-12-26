import pytest
from pyweb import database_projection_cardinality as projection

def test_composite_index(monkeypatch):
    rows=[{"tenant":1,"id":2,"label":"a"},{"tenant":2,"id":2,"label":"b"}]
    monkeypatch.setattr(projection,"checked_projection",lambda *a,**kw:rows)
    assert projection.projection_composite_index(None,["label"],keys=["tenant","id"])=={(1,2):{"label":"a"},(2,2):{"label":"b"}}
    rows.append(dict(rows[0]))
    with pytest.raises(projection.CardinalityError):projection.projection_composite_index(None,["label"],keys=["tenant","id"])
    rows.pop()
    rows[0]["tenant"]=None
    with pytest.raises(projection.CardinalityError):projection.projection_composite_index(None,["label"],keys=["tenant","id"])
