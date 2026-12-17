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

    def template_names(self):
        return tuple(sorted({name for name,locale in self.templates}))

    def locales(self,name):
        return tuple(sorted(locale for key,locale in self.templates if key==name))

    def has_template(self,name,locale):
        return isinstance(self.templates.get((name,locale)),str)

    def resolve_locale(self,name,locale):
        if self.has_template(name,locale):return locale
        if self.has_template(name,self.fallback):return self.fallback
        raise KeyError(name)

    def missing_templates(self,locale):
        return tuple(name for name in self.template_names() if not self.has_template(name,locale))

    def required_variables(self,name,locale):
        from jinja2 import meta
        source=self.templates[(name,self.resolve_locale(name,locale))]
        if len(source)>50000:raise ValueError("Template exceeds budget")
        return tuple(sorted(meta.find_undeclared_variables(self.env.parse(source))))

    def missing_variables(self,name,locale,context):
        return tuple(key for key in self.required_variables(name,locale) if key not in context)

    def render_exact(self,name,locale,context):
        if not self.has_template(name,locale):raise KeyError(name)
        return self.render(name,locale,context)

    def render_many(self,name,locales,context):
        if not isinstance(locales,(list,tuple)) or not 1<=len(locales)<=32 or len(set(locales))!=len(locales):raise ValueError("Invalid locale selection")
        return {locale:self.render(name,locale,context) for locale in locales}

    def with_templates(self,templates):
        return NotificationCatalog({**self.templates,**templates},fallback=self.fallback)
