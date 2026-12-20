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
