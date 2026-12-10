from .core import ServiceProvider
class ProductionDebugGuard(ServiceProvider):
    def boot(self,app):
        if app.debug is not False or app.settings.debug is not False:raise RuntimeError("Production requires debug mode disabled")
