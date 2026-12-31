from types import SimpleNamespace
import pytest
from pyweb.services import Views


def test_bounded_render_closes_template_generator_on_budget_failure(tmp_path,monkeypatch):
    views=Views(tmp_path)
    closed=[]
    def generate(**data):
        try:
            yield "hello"
            yield "world"
        finally:closed.append(True)
    monkeypatch.setattr(views.env,"get_template",lambda name:SimpleNamespace(generate=generate))
    with pytest.raises(ValueError,match="View output exceeds budget"):
        views.render_bounded("page.html",max_bytes=4)
    assert closed==[True]
    assert views.render_bounded("page.html",max_bytes=10).body==b"helloworld"
    assert closed==[True,True]
