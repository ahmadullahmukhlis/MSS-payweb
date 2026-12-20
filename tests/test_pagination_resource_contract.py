import pytest
from pyweb.pagination_resource_contract import checked_resource

def run(items, **kwargs):
    options = dict(total=3, page=1, size=2, url="/items?filter=x", serialize=lambda x: x)
    options.update(kwargs)
    return checked_resource(items, **options)

def test_first_page():
    assert run([1, 2])["data"] == [1, 2]

def test_last_page():
    assert run([3], page=2)["meta"]["to"] == 3

def test_empty_inventory():
    assert run([], total=0)["meta"]["from"] is None

def test_out_of_range():
    with pytest.raises(ValueError): run([], page=3)

def test_invalid_page_type():
    with pytest.raises(ValueError): run([], page=True)

def test_page_size_policy():
    with pytest.raises(ValueError): run([], maximum_size=1)

def test_missing_rows():
    with pytest.raises(ValueError): run([1])

def test_excess_rows_bounded():
    from itertools import count
    with pytest.raises(ValueError): run(count())

def test_no_serialization_on_mismatch():
    seen = []
    with pytest.raises(ValueError): run([1], serialize=seen.append)
    assert seen == []

def test_preserved_query():
    assert 'filter=x' in run([1, 2])["links"]["next"]
