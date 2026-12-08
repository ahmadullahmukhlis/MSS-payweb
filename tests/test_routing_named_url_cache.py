from pyweb.core import Application
from pyweb.routing_named_url_cache import NamedUrls

def test_cache():
    app=Application()
    @app.get("/users/{id}",name="user.show")
    def show(id:int):return {"id":id}
    urls=NamedUrls(app)
    assert urls.path("user.show",id=42)=="/users/42"
    assert urls.path("user.show",id=42)=="/users/42"
    assert urls.stats().hits==1
    @app.get("/health",name="health")
    def health():return {}
    assert urls.path("health")=="/health"
    assert urls.stats().hits==0
