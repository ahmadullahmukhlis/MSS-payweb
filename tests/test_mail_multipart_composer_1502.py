import pytest
from pyweb.mail_multipart_composer import compose_message
def test_compose():
    m=compose_message("a@example.org","b@example.org","Hello","body")
    assert m["Subject"]=="Hello"
    assert m.get_content().strip()=="body"
    m=compose_message("a@example.org","b@example.org","Hello","body",html="<p>body</p>")
    assert m.get_content_type()=="multipart/alternative"
    assert m.get_body(preferencelist=("html",)).get_content().strip()=="<p>body</p>"
    with pytest.raises(ValueError): compose_message("a","b","bad\nheader","body")
    with pytest.raises(TypeError): compose_message("a","b","ok",None)
