import pytest
from pyweb.scout_collection_engine import CollectionEngine
def test_atomic_mutation():
    engine=CollectionEngine("items",fields=["id","name"],searchable=["name"],max_documents=1)
    rev=engine.index_documents([{"id":"a","name":"Alpha"}])
    with pytest.raises(ValueError):engine.mutate_documents(upserts=[{"id":"b","name":"Beta"}],revision=rev)
    assert engine.get_document("a")["name"]=="Alpha"
    result=engine.mutate_documents(upserts=[{"id":"b","name":"Beta"}],deletes=["a"],revision=rev)
    assert result==dict(revision=rev+1,inserted=1,updated=0,deleted=1)
    with pytest.raises(RuntimeError):engine.mutate_documents(deletes=["b"],revision=rev)
    with pytest.raises(LookupError):engine.mutate_documents(deletes=["a"],require_existing=True)
    with pytest.raises(ValueError):engine.mutate_documents(upserts=[{"id":"b","name":"Other"}],deletes=["b"])
    assert engine.get_document("b")["name"]=="Beta"
