from pyweb.inertia_head import PageHead
from pyweb.inertia_navigation_head import head_callback, resolve_head

def test_async_registered_head():
    async def metadata(request):
        return PageHead(title=request["title"])
    assert resolve_head({"Home": metadata}, {"title": "Home"}, "Home").title == "Home"

def test_async_fallback_head():
    async def fallback(request):
        return PageHead(description=request["description"])
    callback = head_callback({"Home": PageHead(title="Home")}, default=fallback)
    assert callback({"description": "Fallback"}, "Other").description == "Fallback"
    assert callback({}, "Home").title == "Home"
