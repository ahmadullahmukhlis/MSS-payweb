from jinja2 import Environment,StrictUndefined,select_autoescape

class NotificationCatalog:
    def __init__(self,templates,*,fallback="en"):
        self.templates=dict(templates)
        self.fallback=fallback
        self.env=Environment(undefined=StrictUndefined,autoescape=select_autoescape(default_for_string=True))
    def render(self,name,locale,context):
        source=self.templates.get((name,locale))
        if source is None:source=self.templates.get((name,self.fallback))
        if not isinstance(source,str) or len(source)>50000:raise KeyError("Unknown or invalid template")
        rendered=self.env.from_string(source).render(**context)
        if len(rendered)>100000:raise ValueError("Rendered message too large")
        return rendered
