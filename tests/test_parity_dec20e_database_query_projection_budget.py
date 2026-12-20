import pytest
import pyweb.database_query_projection_budget as projection

def test_duplicate_projection(monkeypatch):
    monkeypatch.setattr(projection,"project_pairs",lambda *a,**kw:[(1,"a"),(1,"b")])
    assert projection.project_mapping(None,"id","name",duplicates="first")=={1:"a"}
    assert projection.project_mapping(None,"id","name",duplicates="last")=={1:"b"}
    with pytest.raises(ValueError):projection.project_mapping(None,"id","name")
