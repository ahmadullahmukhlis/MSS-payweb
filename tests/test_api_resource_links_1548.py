import pytest
from pyweb.api_resource_links import resource_links

def test_links():
    assert resource_links({})=={}
    assert resource_links({"self":"https://example.org/items/1"})=={"self":{"href":"https://example.org/items/1"}}
    with pytest.raises(ValueError): resource_links({"self":"javascript:alert(1)"})
    with pytest.raises(ValueError): resource_links({"self":"https://user@example.org"})
    with pytest.raises(ValueError): resource_links({"self":"https://example.org","next":"https://example.org/2"},maximum=1)
