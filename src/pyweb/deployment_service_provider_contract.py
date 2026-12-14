from .core import ServiceProvider
class RequiredBindings(ServiceProvider):
    def __init__(self,*keys):
        self.keys=tuple(keys)
        if not self.keys or len(set(self.keys))!=len(self.keys):raise ValueError("Unique binding keys required")
    def boot(self,app):
        container=app.container
        with container._lock:
            if any(key not in container._bindings and key not in container._instances for key in self.keys):raise RuntimeError("Required service binding missing")
