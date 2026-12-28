from jinja2 import StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment
from .localization import Translator
from collections.abc import Mapping
class LocalizedNotifications:
    """Trusted template catalog with restricted attribute access and mutation.

    HTML escaped by default; explicit autoescape=False is for plain text only.
    Sandboxing is defense in depth, not permission to accept arbitrary templates.
    """
    def __init__(self,catalog,*,fallback="en",autoescape=True):
        if not isinstance(catalog,Mapping) or not 1<=len(catalog)<=64 or type(autoescape) is not bool:raise ValueError("Invalid notification catalog")
        self.catalog={}
        for locale,entries in catalog.items():
            name=Translator._locale(locale)
            if name in self.catalog or not isinstance(entries,Mapping) or len(entries)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,str) or len(v)>50000 for k,v in entries.items()):raise ValueError("Invalid localized templates")
            self.catalog[name]=dict(entries)
        self.fallback=Translator._locale(fallback)
        if self.fallback not in self.catalog:raise ValueError("Missing fallback locale")
        self.environment=ImmutableSandboxedEnvironment(undefined=StrictUndefined,autoescape=autoescape)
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

def localized_template_requirements(catalog,requirements):
    if not isinstance(requirements,dict) or not 1<=len(requirements)<=1000:raise ValueError("Invalid template requirements")
    result={}
    for name,fields in requirements.items():
        if not isinstance(name,str) or not name or not isinstance(fields,(list,tuple)) or len(fields)>256 or any(not isinstance(k,str) or not k for k in fields) or len(fields)!=len(set(fields)):raise ValueError("Invalid template contract")
        if name not in catalog.catalog[catalog.fallback]:raise ValueError("Unknown fallback template")
        result[name]=frozenset(fields)
    return result

def localized_template_variables(catalog,locale,name):
    from jinja2 import meta
    resolved,source=catalog.resolve_template(locale,name)
    return resolved,frozenset(meta.find_undeclared_variables(catalog.environment.parse(source)))

def localized_contract_report(catalog,requirements,locales):
    rules=localized_template_requirements(catalog,requirements)
    if not isinstance(locales,(list,tuple)) or not 1<=len(locales)<=64:raise ValueError("Invalid locales")
    normalized=tuple(Translator._locale(v) for v in locales)
    if len(normalized)!=len(set(normalized)):raise ValueError("Duplicate locale")
    report={}
    for locale in normalized:
        report[locale]={}
        for name,fields in rules.items():
            try:resolved,actual=localized_template_variables(catalog,locale,name)
            except KeyError:report[locale][name]={"missing":True};continue
            report[locale][name]={"resolved":resolved,"fallback":resolved!=locale,"missing_fields":tuple(sorted(fields-actual)),"extra_fields":tuple(sorted(actual-fields))}
    return report

def localized_contract_ready(report,*,allow_fallback=False):
    if type(allow_fallback) is not bool:raise ValueError("Invalid fallback policy")
    return all(not row.get("missing") and not row.get("missing_fields") and not row.get("extra_fields") and (allow_fallback or not row.get("fallback")) for locale in report.values() for row in locale.values())

def localized_require_contract(catalog,requirements,locales,*,allow_fallback=False):
    report=localized_contract_report(catalog,requirements,locales)
    if not localized_contract_ready(report,allow_fallback=allow_fallback):raise ValueError("Template contract failed")
    return report

def localized_render_checked(catalog,locale,name,values,requirements,*,allow_fallback=False):
    rules=localized_template_requirements(catalog,requirements)
    if name not in rules or not isinstance(values,Mapping) or set(values)!=rules[name]:raise ValueError("Template context mismatch")
    localized_require_contract(catalog,{name:tuple(rules[name])},[locale],allow_fallback=allow_fallback)
    return catalog.render(locale,name,values)

def localized_render_documents(catalog,messages,requirements,*,maximum=100,allow_fallback=False):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid message budget")
    rows=tuple(islice(messages,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,dict) or set(v)!={"locale","name","values"} for v in rows):raise ValueError("Invalid messages")
    return tuple(localized_render_checked(catalog,**row,requirements=requirements,allow_fallback=allow_fallback) for row in rows)

def localized_catalog_digest(catalog):
    import hashlib,json
    raw=json.dumps({"catalog":catalog.catalog,"fallback":catalog.fallback,"autoescape":catalog.environment.autoescape},sort_keys=True,ensure_ascii=False,separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()

def localized_catalog_changes(previous,current):
    a={(locale,name):source for locale,rows in previous.catalog.items() for name,source in rows.items()}
    b={(locale,name):source for locale,rows in current.catalog.items() for name,source in rows.items()}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])),"fallback_changed":previous.fallback!=current.fallback}

def localized_release_gate(catalog,requirements,locales,expected,*,allow_fallback=False):
    import hmac
    report=localized_require_contract(catalog,requirements,locales,allow_fallback=allow_fallback)
    if not isinstance(expected,str) or not hmac.compare_digest(localized_catalog_digest(catalog),expected):raise ValueError("Catalog changed")
    return report

def localized_exact_template(catalog,locale,name):
    locale=Translator._locale(locale)
    if name not in catalog.catalog.get(locale,{}):raise KeyError(name)
    return catalog.catalog[locale][name]

def localized_render_exact(catalog,locale,name,values,*,max_output=100000):
    localized_exact_template(catalog,locale,name)
    return catalog.render(locale,name,values,max_output=max_output)

def localized_context_for(catalog,locale,name,values):
    if not isinstance(values,Mapping):raise ValueError('Invalid values')
    _,fields=localized_template_variables(catalog,locale,name)
    if not fields<=values.keys():raise ValueError('Missing context')
    return {k:values[k] for k in sorted(fields)}

def localized_render_projected(catalog,locale,name,values,*,max_output=100000):
    return catalog.render(locale,name,localized_context_for(catalog,locale,name,values),max_output=max_output)

def localized_render_inventory(catalog,locales,name,values,*,max_total=1048576):
    if not isinstance(locales,(tuple,list)) or not 1<=len(locales)<=64 or type(max_total) is not int or not 1<=max_total<=10485760:raise ValueError('Invalid batch')
    rows={}
    for locale in locales:
        k=Translator._locale(locale)
        if k in rows:raise ValueError('Duplicate locale')
        rows[k]=localized_render_exact(catalog,k,name,values)
        if sum(len(v.encode()) for v in rows.values())>max_total:raise ValueError('Rendering budget exceeded')
    return rows

def localized_template_coverage(catalog,names,locales):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or not isinstance(locales,(list,tuple)) or len(locales)>64:raise ValueError('Invalid inventory')
    return {Translator._locale(k):tuple(n for n in names if n not in catalog.catalog.get(Translator._locale(k),{})) for k in locales}

def localized_require_coverage(catalog,names,locales):
    rows=localized_template_coverage(catalog,names,locales)
    if any(rows.values()):raise ValueError('Locale coverage incomplete')
    return rows

def localized_render_comparison(catalog,locales,name,values,**limits):
    rows=localized_render_inventory(catalog,locales,name,values,**limits)
    return {k:{'characters':len(v),'bytes':len(v.encode())} for k,v in rows.items()}

def localized_render_with_validators(catalog,locale,name,values,validators):
    from .orm_tools import sync_call
    context=localized_context_for(catalog,locale,name,values)
    if not isinstance(validators,dict) or validators.keys()!=context.keys() or any(not callable(v) for v in validators.values()) or any(sync_call(validators[k],v) is not True for k,v in context.items()):raise ValueError('Invalid rendering context')
    return localized_render_exact(catalog,locale,name,context)

def localized_render_authorized(catalog,locale,name,values,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,Translator._locale(locale),name) is not True:raise PermissionError('Rendering denied')
    return localized_render_projected(catalog,locale,name,values)
