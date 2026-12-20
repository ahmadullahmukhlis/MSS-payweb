import pytest
from pyweb.mail_template_context import template_context

def test_allowed_context():
    assert template_context({"name":"Ada"},allowed=["name"],required=["name"])=={"name":"Ada"}
    with pytest.raises(ValueError):template_context({"extra":1},allowed=["name"])
