from pyweb.container import Container


class Service:
    pass


class Handler:
    def __call__(self, service:Service, name:str):
        return service,name


def test_callable_object_injection_uses_call_annotations():
    container=Container()
    service=Service()
    container.instance(Service,service)
    assert container.call(Handler(),arguments={"name":"Ada"})==(service,"Ada")
    assert container.call(Handler().__call__,arguments={"name":"Bob"})==(service,"Bob")
