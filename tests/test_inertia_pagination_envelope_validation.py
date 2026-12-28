import pytest
from pyweb.inertia_pagination_prop_contract import page_payload, validate_payload, map_items

@pytest.mark.parametrize("field", ["data", "current_page", "per_page", "total", "last_page"])
def test_missing_required_field(field):
    payload = page_payload([1], page=1, per_page=10, total=1)
    del payload[field]
    with pytest.raises(ValueError):
        validate_payload(payload)

@pytest.mark.parametrize("last", [True, 1.0, "1"])
def test_last_page_type(last):
    payload = page_payload([1], page=1, per_page=10, total=1)
    payload["last_page"] = last
    with pytest.raises(ValueError):
        validate_payload(payload)

def test_page_list_is_isolated():
    items = [1]
    payload = page_payload(items, page=1, per_page=10, total=1)
    items.append(2)
    assert payload["data"] == [1]

def test_async_transform():
    async def transform(item):
        return item * 2
    payload = page_payload([1, 2], page=1, per_page=10, total=2)
    with pytest.raises(TypeError, match="synchronous callback"):
        map_items(payload, transform)
    assert map_items(payload, lambda item: item * 2)["data"] == [2, 4]
