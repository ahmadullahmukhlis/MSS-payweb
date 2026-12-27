import pytest
from starlette.responses import Response
from pyweb.inertia import Inertia
from pyweb.inertia_page_response_size_budget import BoundedInertia

@pytest.mark.parametrize("size,status", [(1023,200),(1024,200),(1025,500)])
def test_bounded_render(monkeypatch,size,status):
    monkeypatch.setattr(Inertia,"render",lambda *a,**kw: Response(b"x"*size))
    instance=object.__new__(BoundedInertia)
    instance.max_bytes=1024
    assert instance.render(None,"Home").status_code==status
