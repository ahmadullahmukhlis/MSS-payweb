import pytest
from pyweb.record_projection import project_record
def test_projection():
    assert project_record({'a':1,'b':2},['a'])=={'a':1}
    assert project_record({},['a'],strict=False)=={}
    assert list(project_record({'a':1,'b':2},['b','a']))==['b','a']
    with pytest.raises(KeyError): project_record({},['a'])
    with pytest.raises(ValueError): project_record({'a':1},['a','a'])
