from .core import ServiceProvider
from .reactive import Components
class ReactiveProvider(ServiceProvider):
    def __init__(self,components,current_user,*,dependencies=()):
        if not isinstance(components,Components) or not callable(current_user):raise TypeError("Invalid reactive provider")
        self.components=components
        self.current_user=current_user
        self.dependencies=list(dependencies)
    def register(self,container):
        container.instance(Components,self.components)
    def boot(self,app):
        app.include_router(self.components.router(self.current_user),dependencies=self.dependencies)
