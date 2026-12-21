from types import SimpleNamespace
from pyweb.container import Container
from pyweb.container_service_dependency import request_container, service_keys, resolve_services, resolve_service_aliases, resolve_typed_service, resolve_service_factory, resolve_optional_services, resolve_scoped_service, service_binding_report, install_application_container

def test_request_container():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert request_container(req) is c


def test_service_keys():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert service_keys(['db'])==('db',)


def test_resolve_services():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert resolve_services(['db'])(req)=={'db':7}


def test_resolve_service_aliases():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert resolve_service_aliases({'database':'db'})(req)=={'database':7}


def test_resolve_typed_service():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert resolve_typed_service('db',int)(req)==7


def test_resolve_service_factory():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert resolve_service_factory('db',lambda v:v+1)(req)==8


def test_resolve_optional_services():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert resolve_optional_services({'db':0,'missing':1})(req)=={'db':7,'missing':1}


def test_resolve_scoped_service():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert callable(resolve_scoped_service('db'))


def test_service_binding_report():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert service_binding_report(req,['db'])['db']['lifetime']=='instance'


def test_install_application_container():
    c=Container();c.instance('db',7);req=SimpleNamespace(app=SimpleNamespace(container=c))
    assert install_application_container(SimpleNamespace(),c).container is c
