import pytest
from pyweb.event_schema_versions import EventSchemaVersions

def test_versions():
    s=EventSchemaVersions()
    s.register("order",1,lambda p:{**p,"currency":"USD"})
    s.register("order",2,lambda p:{**p,"version":3})
    assert s.sources("order")==(1,2)
    data={"amount":5}
    assert s.upgrade("order",data,1,3)=={"amount":5,"currency":"USD","version":3}
    assert data=={"amount":5}
    with pytest.raises(ValueError): s.upgrade("order",data,1,4)
    with pytest.raises(ValueError): s.register("order",1,dict)
    with pytest.raises(ValueError): s.upgrade("order",data,3,1)
