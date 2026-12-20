from jinja2 import Environment,StrictUndefined
from .localization import Translator
from collections.abc import Mapping
class LocalizedNotifications:
    def __init__(self,catalog,*,fallback="en",autoescape=False):
        if not isinstance(catalog,Mapping) or not 1<=len(catalog)<=64 or type(autoescape) is not bool:raise ValueError("Invalid notification catalog")
        self.catalog={}
        for locale,entries in catalog.items():
            name=Translator._locale(locale)
            if name in self.catalog or not isinstance(entries,Mapping) or len(entries)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,str) or len(v)>50000 for k,v in entries.items()):raise ValueError("Invalid localized templates")
            self.catalog[name]=dict(entries)
        self.fallback=Translator._locale(fallback)
        if self.fallback not in self.catalog:raise ValueError("Missing fallback locale")
        self.environment=Environment(undefined=StrictUndefined,autoescape=autoescape)
    def render(self,locale,name,values,*,max_output=100000):
        if type(max_output) is not int or not 1<=max_output<=100000 or not isinstance(values,Mapping) or len(values)>256 or any(not isinstance(k,str) for k in values):raise ValueError("Invalid rendering policy")
        locale=Translator._locale(locale)
        template=next((self.catalog[k][name] for k in dict.fromkeys((locale,locale.split("-")[0],self.fallback)) if name in self.catalog.get(k,{})),None)
        if template is None:raise KeyError(name)
        result=[];size=0
        for part in self.environment.from_string(template).generate(**values):
            size+=len(part)
            if size>max_output:raise ValueError("Notification output exceeded")
            result.append(part)
        return "".join(result)

    def available_locales(self):
        return tuple(sorted(self.catalog))

    def available_names(self):
        return tuple(sorted({name for entries in self.catalog.values() for name in entries}))

    def locale_chain(self,locale):
        token=Translator._locale(locale)
        return tuple(dict.fromkeys((locale,token,token.split("-")[0],self.fallback)))

    def resolve_template(self,locale,name):
        for candidate in self.locale_chain(locale):
            source=self.catalog.get(Translator._locale(candidate),{}).get(name)
            if source is not None:return Translator._locale(candidate),source
        raise KeyError(name)

    def render_preferred(self,locale,name,values):
        return self.render(locale,name,values)

    def missing_names(self,locale):
        return tuple(sorted(set(self.catalog[self.fallback])-set(self.catalog.get(Translator._locale(locale),{}))))

    def extra_names(self,locale):
        return tuple(sorted(set(self.catalog.get(Translator._locale(locale),{}))-set(self.catalog[self.fallback])))

    def coverage(self,locale):
        reference=set(self.catalog[self.fallback])
        return len(reference & set(self.catalog.get(Translator._locale(locale),{}))),len(reference)

    def with_locale(self,locale,entries):
        if not isinstance(locale,str) or not locale or not isinstance(entries,dict):raise ValueError("Invalid catalog")
        locale=Translator._locale(locale)
        return LocalizedNotifications({**self.catalog,locale:{**self.catalog.get(locale,{}),**entries}},fallback=self.fallback,autoescape=self.environment.autoescape)

    def render_batch(self,locale,messages):
        if not isinstance(messages,(list,tuple)) or not 1<=len(messages)<=32:raise ValueError("Invalid message batch")
        return tuple(self.render_preferred(locale,name,values) for name,values in messages)
