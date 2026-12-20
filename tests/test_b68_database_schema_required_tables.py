import pytest
from pyweb.database_schema_required_tables import SchemaContract
@pytest.mark.parametrize("requirements,options", [
    ([],{}), ({" ":[]},{}), ({"a":"id"},{}), ({"a":None},{}),
    ({"a":["id","id"]},{}), ({"a":["\n"]},{}),
    ({"a":[],"b":[]},{"max_tables":1}), ({"a":["x","y"]},{"max_columns":1}),
    ({"a":[]},{"schema":" "}),
])
def test_invalid_contract(requirements,options):
    with pytest.raises(ValueError): SchemaContract(requirements,**options)
def test_snapshot_generator():
    assert SchemaContract({"a":iter(["id"])},max_columns=1).requirements=={"a":frozenset(["id"])}
