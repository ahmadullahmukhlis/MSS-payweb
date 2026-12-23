from fastapi import APIRouter,Depends
from pyweb.route_group import RouteGroup

def test_group_composition():
    def auth(): pass
    outer=RouteGroup().prefix("/api").named("api").tagged("outer").with_dependencies(Depends(auth))
    inner=RouteGroup().prefix("/v1").named("v1").tagged("inner").with_dependencies(Depends(auth))
    group=outer.compose(inner)
    assert group.path_prefix=="/api/v1"
    assert group.has_all_tags("outer","inner")
    assert group.has_all_dependencies(auth)
    assert group.dependency_callbacks()==(auth,auth)
    assert len(group.unique_dependencies().dependencies)==1
    assert group.contains_path("/api/v1/items")
    assert not group.contains_path("/api/v10/items")
    assert group.contains_name("api.v1.items")
    assert not group.contains_name("api.v2.items")
    router=APIRouter()
    def endpoint(): return {}
    group.get(router,"/items",endpoint,name="items")
    group.trace(router,"/items",endpoint,name="trace")
    assert group.route_catalog(router)==({"path":"/api/v1/items","name":"api.v1.items","methods":("GET",)},{"path":"/api/v1/items","name":"api.v1.trace","methods":("TRACE",)})
    group.get(router,"/items",endpoint,name="duplicate")
    assert group.route_conflicts(router)==(("/api/v1/items","GET"),)
