import pytest
from pyweb.installer_template_variable_validation import render_template
def test_template():
    assert render_template("Project: ${name}",{"name":"demo"})=="Project: demo"
    with pytest.raises(ValueError):render_template("$name",{})
    with pytest.raises(ValueError):render_template("$name",{"name":"demo","secret":"unused"})
    with pytest.raises(ValueError):render_template("$name",{"name":"demo"},max_bytes=2)
