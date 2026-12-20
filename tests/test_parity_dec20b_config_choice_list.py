import pytest
from pyweb.config_choice_list import choice_list

def test_bounded_choice_list():
    assert choice_list("a,b",{"a","b"},maximum=2)==("a","b")
    with pytest.raises(ValueError):
        choice_list("a,b,c",{"a","b","c"},maximum=2)
    with pytest.raises(ValueError):
        choice_list(" "*1048577,{"a"})
