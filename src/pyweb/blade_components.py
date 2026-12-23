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

def class_tokens(value):
    if not isinstance(value,str) or len(value)>2048:raise ValueError('Invalid class value')
    return tuple(dict.fromkeys(value.split()))

def conditional_classes(values):
    if not isinstance(values,Mapping) or len(values)>100 or any(type(v) is not bool for v in values.values()):raise ValueError('Invalid class conditions')
    return ' '.join(dict.fromkeys(token for key,enabled in values.items() if enabled for token in class_tokens(key)))

def bag_classes(bag,conditions):
    return bag.add_class(conditional_classes(conditions))

def bag_remove_classes(bag,*names):
    remove={v for name in names for v in class_tokens(name)}
    return bag.with_value('class',' '.join(v for v in class_tokens(bag.get('class','')) if v not in remove))

def bag_data(bag,values):
    import json
    if not isinstance(values,Mapping) or len(values)>32:raise ValueError('Invalid data attributes')
    return AttributeBag({**bag.all(),**{'data-'+k:json.dumps(v,allow_nan=False,separators=(',',':')) if not isinstance(v,str) else v for k,v in values.items()}})

def bag_aria(bag,values):
    if not isinstance(values,Mapping) or len(values)>32:raise ValueError('Invalid aria attributes')
    if any(type(v) not in (str,bool,int) for v in values.values()):raise ValueError('Invalid aria value')
    return AttributeBag({**bag.all(),**{'aria-'+k:str(v).lower() if type(v) is bool else str(v) for k,v in values.items()}})

def bag_without_empty(bag):
    return AttributeBag({k:v for k,v in bag.all().items() if v!=''})

def bag_merge_many(*bags):
    if len(bags)>32 or any(not isinstance(b,AttributeBag) for b in bags):raise ValueError('Invalid bags')
    result=AttributeBag()
    for bag in bags:result=bag.merge(result.all())
    return result

def render_fragment(components,items,*,maximum=1048576):
    if not isinstance(items,(tuple,list)) or len(items)>100 or type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError('Invalid fragment budget')
    parts=[];size=0
    for name,options in items:
        rendered=components.render(name,**options);size+=len(rendered.encode())
        if size>maximum:raise ValueError('Fragment output exceeds budget')
        parts.append(rendered)
    return Markup('').join(parts)

def render_component_slot(components,parent,slot,child,*,parent_props=None,child_options=None):
    if slot not in components.interface(parent)['slots']:raise ValueError('Unknown slot')
    content=components.render(child,**(child_options or {}))
    return components.render(parent,props=parent_props,slots={slot:content})
