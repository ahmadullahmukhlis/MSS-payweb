"""Application integration for existing stateful reactive components."""
from .core import ServiceProvider
from .live_components import LiveComponents
from .livewire_release import release_router
class LivewireProvider(ServiceProvider):
    def __init__(self,components,current_user,*,dependencies=()):
        if not isinstance(components,LiveComponents) or not callable(current_user):raise TypeError("Components and authenticated dependency required")
        self.components=components;self.current_user=current_user;self.dependencies=tuple(dependencies)
    def register(self,container):
        container.instance(LiveComponents,self.components)
    def boot(self,app):
        app.include_router(self.components.router(self.current_user),dependencies=list(self.dependencies))
        app.include_router(release_router(self.components,self.current_user),dependencies=list(self.dependencies))
