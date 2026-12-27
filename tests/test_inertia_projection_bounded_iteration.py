import pytest
from pyweb.inertia_page_prop_projection import merge_projections, project_groups, project_records

def test_merge_rejects_oversized_mapping():
    with pytest.raises(ValueError):
        merge_projections({f"field{i}": i for i in range(101)})

def test_group_total_budget():
    fields = [f"field{i}" for i in range(100)]
    record = dict.fromkeys(fields, 1)
    with pytest.raises(ValueError, match="Group projection budget"):
        project_groups(record, {f"group{i}": fields for i in range(11)})

def test_group_generators():
    assert project_groups({"name": "A"}, {"profile": iter(["name"])}) == {"profile": {"name": "A"}}

@pytest.mark.parametrize("records", ["abc", b"abc", {"name": "A"}])
def test_reject_nonrecord_collections(records):
    with pytest.raises(ValueError):
        project_records(records, ["name"])

def test_valid_record_collection():
    assert project_records([{"name": "A", "secret": 1}], ["name"]) == [{"name": "A"}]
