import pytest
from pyweb.validation_record_intake import (
    admit_records,intake_strict,intake_require_ids,intake_merge_disjoint,
    intake_strict_types,intake_checked_transform,
)

POLICY=dict(required=["id"],allowed=["id","data"],identity="id")

def test_legacy_admission_rejects_awaitable():
    async def check(value):return False
    with pytest.raises(TypeError):
        admit_records([{"id":1}],validators={"id":check},**POLICY)

def test_strict_snapshot_and_validator_isolation():
    source=[{"id":1,"data":[1]},{"id":2,"data":[2]}]
    def check(value):
        value.append(99)
        source[1]["id"]=1
        source[1]["data"].append(88)
        return True
    rows=intake_strict(source,validators={"data":check},**POLICY)
    assert rows==[{"id":1,"data":[1]},{"id":2,"data":[2]}]
    rows[0]["data"].append(3)
    assert source[0]["data"]==[1]

def test_require_and_merge_validate_once():
    seen=[]
    def check(value):seen.append(value);return True
    policy=dict(POLICY,validators={"id":check})
    assert intake_require_ids([{"id":1}],[1],**policy)==[{"id":1}]
    assert seen==[1]
    seen.clear()
    assert intake_merge_disjoint([{"id":1}],[{"id":2}],**policy)==[{"id":1},{"id":2}]
    assert seen==[1,2]

def test_combined_inventory_budget_precedes_validation():
    def check(value):pytest.fail("validator executed")
    with pytest.raises(ValueError):
        intake_merge_disjoint([{"id":1}],[{"id":2}],maximum=1,validators={"id":check},**POLICY)

def test_types_snapshot_and_transform_reusable_policy():
    types={"id":int}
    def check(value):
        types["id"]=str
        return True
    assert intake_strict_types([{"id":1}],types=types,validators={"id":check},**POLICY)==[{"id":1}]
    assert intake_checked_transform([{"id":1}],lambda row:{"id":row["id"]+1},
        required=iter(["id"]),allowed=iter(["id"]),identity="id")==[{"id":2}]
