from .core import ServiceProvider

class ServiceContract(ServiceProvider):
    def __init__(self,requirements):
        self.requirements=dict(requirements)
        if not all(isinstance(kind,type) for kind in self.requirements.values()):raise TypeError("Expected service types")
    def boot(self,app):
        for key,kind in self.requirements.items():
            service=app.container.resolve(key)
            if not isinstance(service,kind):raise TypeError("Service contract mismatch: "+str(key))
