import pytest
from pyweb.inertia_page_prop_projection import project_props
def test_projection():
    assert project_props({"id":1,"secret":"hidden"},["id"])=={"id":1}
    with pytest.raises(ValueError):project_props({},["__proto__"])
    with pytest.raises(KeyError):project_props({},["missing"])
