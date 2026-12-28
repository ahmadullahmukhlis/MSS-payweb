import pytest
from pyweb.inertia_head import PageHead
from pyweb.inertia_navigation_head import head_callback, resolve_head

def test_async_registered_head():
    async def metadata(request):
        return PageHead(title=request["title"])
    with pytest.raises(TypeError,match="synchronous callback"):
        resolve_head({"Home":metadata},{"title":"Home"},"Home")
    assert resolve_head({"Home":lambda request:PageHead(title=request["title"])},{"title":"Home"},"Home").title=="Home"

def test_async_fallback_head():
    async def fallback(request):
        return PageHead(description=request["description"])
    callback = head_callback({"Home": PageHead(title="Home")}, default=fallback)
    with pytest.raises(TypeError,match="synchronous callback"):
        callback({"description":"Fallback"},"Other")
    synchronous=head_callback({"Home":PageHead(title="Home")},default=lambda request:PageHead(description=request["description"]))
    assert synchronous({"description":"Fallback"},"Other").description=="Fallback"
    assert callback({}, "Home").title == "Home"
