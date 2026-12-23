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

    def available_locales(self):
        return tuple(sorted({locale for _,locale in self.templates}))

    def coverage(self,locale):
        if not _label(locale): raise ValueError('Invalid locale')
        names=self.template_names();missing=self.missing_templates(locale)
        return {'total':len(names),'present':len(names)-len(missing),'missing':missing}

    def with_fallback(self,locale):
        return NotificationCatalog(self.templates,fallback=locale)

    def without_template(self,name,locale):
        if not _label(name) or not _label(locale): raise ValueError('Invalid template')
        return NotificationCatalog({k:v for k,v in self.templates.items() if k!=(name,locale)},fallback=self.fallback)

    def variable_mismatches(self,name,locale):
        expected=set(self.required_variables(name,self.fallback))
        if not self.has_template(name,locale): raise KeyError(name)
        actual=set(self.required_variables(name,locale))
        return {'missing':tuple(sorted(expected-actual)),'extra':tuple(sorted(actual-expected))}

    def audit_locale(self,locale):
        return {**self.coverage(locale),'variables':{name:self.variable_mismatches(name,locale) for name in self.template_names() if self.has_template(name,locale) and self.has_template(name,self.fallback)}}

    def render_batch(self,entries,*,max_output=100000,max_total=1000000):
        if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100 or type(max_total) is not int or not 1<=max_total<=1000000: raise ValueError('Invalid rendering batch')
        result=[];size=0
        for name,locale,context in entries:
            value=self.render_checked(name,locale,context,max_output=max_output);size+=len(value.encode())
            if size>max_total: raise ValueError('Batch exceeds budget')
            result.append(value)
        return tuple(result)

    def render_with_locale(self,name,locale,context):
        actual=self.resolve_locale(name,locale)
        return {'locale':actual,'text':self.render(name,actual,context)}

    def source_digest(self,name,locale):
        import hashlib
        return hashlib.sha256(self.templates[(name,self.resolve_locale(name,locale))].encode()).hexdigest()

    def require_complete(self,locale):
        report=self.audit_locale(locale)
        if report['missing'] or any(v['missing'] or v['extra'] for v in report['variables'].values()): raise ValueError('Incomplete locale catalog')
        return report

    def count(self):
        return len(self.templates)

    def select_names(self,names):
        if not isinstance(names,(tuple,list)) or any(not _label(n) for n in names): raise ValueError("Invalid names")
        if not set(names)<=set(self.template_names()): raise KeyError("Unknown template")
        return NotificationCatalog({k:v for k,v in self.templates.items() if k[0] in names},fallback=self.fallback)

    def select_locales(self,locales):
        if not isinstance(locales,(list,tuple)) or any(not _label(l) for l in locales): raise ValueError("Invalid locales")
        return NotificationCatalog({k:v for k,v in self.templates.items() if k[1] in locales},fallback=self.fallback)

    def exact_source(self,name,locale):
        if not self.has_template(name,locale): raise KeyError(name)
        return self.templates[(name,locale)]

    def syntax_errors(self):
        from jinja2 import TemplateSyntaxError
        errors={}
        for key,source in self.templates.items():
            try: self.env.parse(source)
            except TemplateSyntaxError as exc: errors[key]=exc.lineno
        return errors

    def source_manifest(self):
        import hashlib
        return {k:hashlib.sha256(v.encode("utf-8")).hexdigest() for k,v in sorted(self.templates.items())}

    def manifest_diff(self,other):
        if not isinstance(other,NotificationCatalog): raise TypeError("Expected catalog")
        a,b=self.source_manifest(),other.source_manifest()
        return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

    def fallback_missing(self):
        return self.missing_templates(self.fallback)

    def require_valid_sources(self):
        if self.syntax_errors() or self.fallback_missing(): raise ValueError("Invalid template release")
        return self

    def render_context_projection(self,name,locale,context):
        if not isinstance(context,Mapping): raise ValueError("Expected context")
        return {key:context[key] for key in self.required_variables(name,locale) if key in context}
