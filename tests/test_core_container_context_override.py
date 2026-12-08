from pyweb.container import Container
from pyweb.core_container_context_override import isolated_container
def test_override():
    root=Container()
    root.instance("mail","real")
    root.bind("service",lambda c:c.resolve("mail"),scoped=True)
    with isolated_container(root,{"mail":"fake"}) as child:assert child.resolve("service")=="fake"
    with root.scope():assert root.resolve("service")=="real"
