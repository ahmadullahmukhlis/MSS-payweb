from .inertia import key
class SharedProps:
    def __init__(self,providers=()):
        self.providers=tuple(providers)
        if not all(callable(p) for p in self.providers):raise TypeError("Provider callbacks required")
    def __call__(self,request):
        result={}
        for provider in self.providers:
            values=provider(request)
            if not isinstance(values,dict) or any(not key(k) for k in values):raise ValueError("Invalid shared props")
            if result.keys() & values.keys():raise ValueError("Duplicate shared prop")
            result.update(values)
        return result

def validate_providers(providers):
    from itertools import islice
    rows=tuple(islice(providers,101))
    if len(rows)>100 or any(not callable(p) for p in rows):raise ValueError("Invalid providers")
    return rows

def compose_providers(*providers):
    return SharedProps(validate_providers(providers))

def extend_pipeline(pipeline,*providers):
    return SharedProps(validate_providers((*pipeline.providers,*providers)))

def conditional_provider(predicate,provider):
    if not callable(predicate) or not callable(provider):raise TypeError("Callbacks required")
    def resolve(request):
        result=predicate(request)
        if type(result) is not bool:raise ValueError("Predicate must return bool")
        return provider(request) if result else {}
    return resolve

def selected_provider(provider,names):
    if not callable(provider) or not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not key(n) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid selection")
    names=tuple(names)
    def resolve(request):
        values=provider(request)
        if not isinstance(values,dict) or not set(names)<=values.keys():raise ValueError("Missing selected prop")
        return {n:values[n] for n in names}
    return resolve

def require_props(pipeline,request,names):
    if not isinstance(names,(tuple,list)) or any(not key(n) for n in names):raise ValueError("Invalid prop names")
    values=pipeline(request)
    if not set(names)<=values.keys():raise ValueError("Required shared prop missing")
    return values

def bounded_pipeline(pipeline,*,max_props=100):
    if type(max_props) is not int or not 1<=max_props<=1000:raise ValueError("Invalid prop budget")
    def resolve(request):
        values=pipeline(request)
        if len(values)>max_props:raise ValueError("Shared prop budget exceeded")
        return values
    return resolve

def pipeline_report(pipeline,request):
    values=pipeline(request)
    return {"providers":len(pipeline.providers),"count":len(values),"keys":tuple(sorted(values))}

def namespace_provider(name,provider):
    if not key(name) or not callable(provider):raise ValueError("Invalid provider namespace")
    def resolve(request):
        values=provider(request)
        if not isinstance(values,dict) or any(not key(k) for k in values):raise ValueError("Invalid shared props")
        return {name:values}
    return resolve

def require_allowed_props(pipeline,request,names):
    if not isinstance(names,(tuple,list,set,frozenset)) or any(not key(n) for n in names):raise ValueError("Invalid allowlist")
    values=pipeline(request)
    if not values.keys()<=set(names):raise ValueError("Unexpected shared prop")
    return values
