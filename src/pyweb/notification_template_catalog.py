from jinja2 import Environment,StrictUndefined,select_autoescape
from itertools import islice
from collections.abc import Mapping
def _label(value):
    return isinstance(value,str) and 1<=len(value)<=128 and bool(value.strip()) and all(ord(c)>=32 and ord(c)!=127 for c in value)
class NotificationCatalog:
    def __init__(self,templates,*,fallback="en"):
        if not _label(fallback): raise ValueError("Invalid fallback locale")
        if not isinstance(templates,Mapping) or len(templates)>1000: raise ValueError("Invalid template catalog")
        self.templates=dict(templates)
        for k,v in self.templates.items():
            if not isinstance(k,tuple) or len(k)!=2 or not all(_label(x) for x in k) or not isinstance(v,str) or len(v)>50000: raise ValueError("Invalid template")
        self.fallback=fallback
        self.env=Environment(undefined=StrictUndefined,autoescape=select_autoescape(default_for_string=True))
    def render(self,name,locale,context,*,max_output=100000):
        if not _label(name) or not _label(locale) or not isinstance(context,Mapping) or len(context)>256 or any(not isinstance(k,str) for k in context) or type(max_output) is not int or not 1<=max_output<=100000: raise ValueError("Invalid rendering policy")
        source=self.templates.get((name,locale))
        if source is None: source=self.templates.get((name,self.fallback))
        if not isinstance(source,str) or len(source)>50000: raise KeyError("Unknown or invalid template")
        parts=[];size=0
        for part in self.env.from_string(source).generate(**context):
            size+=len(part)
            if size>max_output: raise ValueError("Rendered message too large")
            parts.append(part)
        return "".join(parts)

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
        if not isinstance(templates,Mapping) or len(templates)>1000:raise ValueError("Invalid template catalog")
        return NotificationCatalog({**self.templates,**templates},fallback=self.fallback)

    def render_checked(self,name,locale,context,*,max_output=100000):
        if not isinstance(context,Mapping) or len(context)>256 or any(not isinstance(key,str) for key in context):
            raise ValueError("Invalid rendering context")
        missing=self.missing_variables(name,locale,context)
        if missing:raise ValueError("Missing template variables: "+", ".join(missing))
        return self.render(name,locale,context,max_output=max_output)
