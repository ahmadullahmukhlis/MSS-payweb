from jinja2 import Environment,StrictUndefined

class LocalizedNotifications:
    def __init__(self,catalog,*,fallback="en"):
        self.catalog={locale:dict(entries) for locale,entries in catalog.items()}
        if fallback not in self.catalog:raise ValueError("Missing fallback locale")
        self.fallback=fallback
        self.environment=Environment(undefined=StrictUndefined,autoescape=False)
    def render(self,locale,name,values):
        template=self.catalog.get(locale,{}).get(name)
        if template is None:template=self.catalog[self.fallback].get(name)
        if template is None:raise KeyError(name)
        return self.environment.from_string(template).render(**values)
