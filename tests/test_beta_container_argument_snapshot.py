from pyweb.container import Container


class Service:
    pass


class Consumer:
    def __init__(self, service:Service, name:str):
        self.service=service
        self.name=name


def test_dependency_factories_cannot_replace_supplied_arguments():
    container=Container()
    supplied={"name":"original"}
    def factory(current):
        supplied["name"]="modified"
        return Service()
    container.bind(Service,factory)
    def callback(service:Service,name:str):
        return name
    assert container.call(callback,arguments=supplied)=="original"
    supplied["name"]="original"
    assert container.build(Consumer,arguments=supplied).name=="original"
