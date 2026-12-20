import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine
from pyweb.database_schema_primary_key_contract import check_primary_keys
@pytest.mark.parametrize("requirements,options", [
    ({"a":"id"},{}),({"a":[]},{}),({"a":["id","id"]},{}),
    ({"a":[True]},{}),({" ":["id"]},{}),({"a":["x","y"]},{"max_columns":1}),
    ({"a":["x"],"b":["y"]},{"max_tables":1}),({"a":["x"]},{"schema":"\n"}),
    ({"a":["x"]},{"max_columns":True}),
])
def test_preflight(requirements,options):
    with pytest.raises(ValueError): check_primary_keys(None,requirements,**options)
def test_composite_order():
    engine=create_engine("sqlite://")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE demo (a INTEGER, b INTEGER, PRIMARY KEY(a,b))")
    db=SimpleNamespace(engine=engine)
    assert check_primary_keys(db,{"demo":iter(["b","a"])})=={"demo":{"expected":["b","a"],"actual":["a","b"]}}
    engine.dispose()
