import pytest
from pyweb.inertia_pagination_prop_contract import page_payload
def test_pagination():
    assert page_payload([{"id":3}],page=2,per_page=2,total=3)["last_page"]==2
    with pytest.raises(ValueError):page_payload([],page=3,per_page=2,total=3)
    with pytest.raises(ValueError):page_payload([1,2],page=2,per_page=2,total=3)
