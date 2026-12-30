from pyweb.container import Container


class Service:
    pass


class Consumer:
    def __init__(self, service:"Service", name:str):
        self.service=service
        self.name=name


def test_class_callback_resolves_forward_constructor_annotations():
    container=Container()
    service=Service()
    container.instance(Service,service)
    value=container.call(Consumer,arguments={"name":"Ada"})
    assert isinstance(value,Consumer)
    assert value.service is service
    assert value.name=="Ada"
