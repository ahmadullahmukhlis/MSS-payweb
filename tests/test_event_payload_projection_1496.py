import pytest
from pyweb.event_payload_projection import project_payload
def test_projection():
    data={"id":1,"secret":"hidden","items":[1]}
    result=project_payload(data,["id","items"],required=["id"])
    assert result=={"id":1,"items":[1]}
    assert "secret" not in result
    data["items"].append(2)
    assert result["items"]==[1]
    assert project_payload({},["optional"])=={}
    with pytest.raises(ValueError): project_payload({},["id"],required=["id"])
