import pytest
from pyweb.config_choice_list import choice_list
def test_choices():
    assert choice_list("",{"a"})==()
    assert choice_list("a, b",{"a","b"})==("a","b")
    assert choice_list("b:a",{"a","b"},separator=":")==("b","a")
    with pytest.raises(ValueError): choice_list("a,a",{"a"})
    with pytest.raises(ValueError): choice_list("c",{"a"})
