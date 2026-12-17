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

    def available_locales(self):
        return tuple(sorted(self.catalog))

    def available_names(self):
        return tuple(sorted({name for entries in self.catalog.values() for name in entries}))

    def locale_chain(self,locale):
        if not isinstance(locale,str) or not locale:raise ValueError("Invalid locale")
        token=locale.replace("_","-")
        return tuple(dict.fromkeys((locale,token,token.split("-")[0],self.fallback)))

    def resolve_template(self,locale,name):
        for candidate in self.locale_chain(locale):
            source=self.catalog.get(candidate,{}).get(name)
            if source is not None:return candidate,source
        raise KeyError(name)

    def render_preferred(self,locale,name,values):
        _,source=self.resolve_template(locale,name)
        if not isinstance(source,str) or len(source)>50000:raise ValueError("Invalid template")
        result=self.environment.from_string(source).render(**values)
        if len(result.encode("utf-8"))>100000:raise ValueError("Rendered message exceeds limit")
        return result

    def missing_names(self,locale):
        return tuple(sorted(set(self.catalog[self.fallback])-set(self.catalog.get(locale,{}))))

    def extra_names(self,locale):
        return tuple(sorted(set(self.catalog.get(locale,{}))-set(self.catalog[self.fallback])))

    def coverage(self,locale):
        reference=set(self.catalog[self.fallback])
        return len(reference & set(self.catalog.get(locale,{}))),len(reference)

    def with_locale(self,locale,entries):
        if not isinstance(locale,str) or not locale or not isinstance(entries,dict):raise ValueError("Invalid catalog")
        return LocalizedNotifications({**self.catalog,locale:{**self.catalog.get(locale,{}),**entries}},fallback=self.fallback)

    def render_batch(self,locale,messages):
        if not isinstance(messages,(list,tuple)) or not 1<=len(messages)<=32:raise ValueError("Invalid message batch")
        return tuple(self.render_preferred(locale,name,values) for name,values in messages)
