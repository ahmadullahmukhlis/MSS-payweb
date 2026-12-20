from pyweb.event_schema_versions import EventSchemaVersions
import pytest

def test_schema_path():
    versions=EventSchemaVersions()
    versions.register("orders",1,lambda data:{**data,"version":2})
    assert versions.can_upgrade("orders",1,2)
    assert not versions.can_upgrade("orders",1,3)
    assert versions.upgrade("orders",{},1,2)=={"version":2}
    async def bad(data):return data
    versions.register("orders",2,bad)
    with pytest.raises(TypeError):versions.upgrade("orders",{},2,3)
