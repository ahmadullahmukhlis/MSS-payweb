import pytest
from pyweb.mail_template_context import template_context
def test_context():
    assert template_context({})=={}
    assert template_context({"name":"A"},defaults={"name":"B","locale":"en"})=={"name":"A","locale":"en"}
    data={"items":[1]}
    result=template_context(data)
    data["items"].append(2)
    assert result=={"items":[1]}
    with pytest.raises(ValueError): template_context({},required=["name"])
    with pytest.raises(ValueError): template_context({"bad-key":1})
