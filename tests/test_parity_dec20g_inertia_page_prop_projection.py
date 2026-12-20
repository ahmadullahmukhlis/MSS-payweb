from pyweb.inertia_page_prop_projection import project_with_defaults
import pytest

def test_defaults():
    defaults={"tags":[],"count":0}
    result=project_with_defaults({"id":1,"count":3},["id"],defaults)
    assert result=={"id":1,"count":3,"tags":[]}
    result["tags"].append("new")
    assert defaults["tags"]==[]
    with pytest.raises(ValueError):project_with_defaults({"id":1},["id"],{"id":0})
