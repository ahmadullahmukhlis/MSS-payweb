"""Trusted Jinja components with explicit named slots and escaped attributes."""
import re
from collections.abc import Mapping
from jinja2 import Environment,StrictUndefined,select_autoescape
from markupsafe import Markup,escape

NAME=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
ATTR=re.compile(r"(?:class|id|title|role|aria-[a-z0-9-]+|data-[a-z0-9-]+)")

def attributes(values):
    if not isinstance(values,Mapping) or len(values)>32: raise ValueError("Invalid attribute bag")
    result=[]
    for key,value in sorted(values.items()):
        if not isinstance(key,str) or not ATTR.fullmatch(key): raise ValueError("Unsupported attribute")
        if not isinstance(value,str) or len(value)>2048: raise ValueError("Invalid attribute value")
        result.append(f'{key}="{escape(str(value))}"')
    return Markup(" ".join(result))

class Components:
    def __init__(self):
        self.env=Environment(autoescape=select_autoescape(default=True),undefined=StrictUndefined)
        self.templates={}
        self.env.globals["attributes"]=attributes

    def register(self,name,template,*,props=(),slots=()):
        if not isinstance(name,str) or not NAME.fullmatch(name) or name in self.templates: raise ValueError("Invalid component name")
        props,slots=frozenset(props),frozenset(slots)
        if len(props)+len(slots)>64 or any(not isinstance(n,str) or not NAME.fullmatch(n) or n in {"slots","attrs"} for n in props|slots) or props&slots:
            raise ValueError("Invalid component interface")
        if not isinstance(template,str) or len(template.encode())>65536: raise ValueError("Invalid template")
        self.templates[name]=(self.env.from_string(template),props,slots)

    def render(self,name,*,props=None,slots=None,attrs=None):
        template,allowed_props,allowed_slots=self.templates[name]
        props={} if props is None else dict(props)
        slots={} if slots is None else dict(slots)
        if not props.keys()<=allowed_props or not slots.keys()<=allowed_slots:
            raise ValueError("Unknown component argument")
        if any(not isinstance(value,str) or len(value)>65536 for value in slots.values()):
            raise ValueError("Invalid slot content")
        # Plain slot strings remain escaped; only explicitly trusted Markup renders as HTML.
        result=template.render(**props,slots=slots,attrs=attributes({} if attrs is None else attrs))
        if len(result.encode())>1048576: raise ValueError("Component output too large")
        return Markup(result)


    def has(self,name):
        return isinstance(name,str) and name in self.templates

    def names(self):
        return tuple(self.templates)

    def forget(self,name):
        return self.templates.pop(name,None) is not None

    def clear(self):
        count=len(self.templates)
        self.templates.clear()
        return count

    def interface(self,name):
        _,props,slots=self.templates[name]
        return {'props':tuple(sorted(props)),'slots':tuple(sorted(slots))}

    def catalog(self):
        return {name:self.interface(name) for name in self.names()}

    def render_if(self,condition,name,**kwargs):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.render(name,**kwargs) if condition else Markup('')

    def render_many(self,name,items):
        if not isinstance(items,(tuple,list)) or len(items)>100: raise ValueError('Invalid render batch')
        return tuple(self.render(name,props=item) for item in items)

    def register_if_missing(self,name,template,**options):
        if self.has(name): return False
        self.register(name,template,**options)
        return True

    def render_with_attributes(self,name,bag,**kwargs):
        if not isinstance(bag,AttributeBag): raise TypeError('Expected AttributeBag')
        return self.render(name,attrs=bag.all(),**kwargs)

class AttributeBag:
    """Immutable, restricted HTML attributes for trusted component templates."""
    def __init__(self,values=None):
        values={} if values is None else values
        attributes(values)
        self._values=dict(values)

    def all(self):
        return dict(self._values)

    def get(self,key,default=None):
        return self._values.get(key,default)

    def has(self,key):
        return key in self._values

    def only(self,*keys):
        return AttributeBag({key:self._values[key] for key in keys if key in self._values})

    def except_keys(self,*keys):
        return AttributeBag({key:value for key,value in self._values.items() if key not in keys})

    def merge(self,defaults):
        attributes(defaults)
        values={**defaults,**self._values}
        if 'class' in defaults and 'class' in self._values:
            values['class']=' '.join(dict.fromkeys((defaults['class']+' '+self._values['class']).split()))
        return AttributeBag(values)

    def with_value(self,key,value):
        return AttributeBag({**self._values,key:value})

    def add_class(self,*names):
        if any(not isinstance(name,str) for name in names): raise TypeError('Expected class strings')
        classes=' '.join(dict.fromkeys((' '.join([self.get('class',''),*names])).split()))
        return self.with_value('class',classes)

    def where_starts_with(self,prefix):
        if not isinstance(prefix,str) or not prefix: raise ValueError('Invalid prefix')
        return AttributeBag({k:v for k,v in self._values.items() if k.startswith(prefix)})

    def render(self):
        return attributes(self._values)
