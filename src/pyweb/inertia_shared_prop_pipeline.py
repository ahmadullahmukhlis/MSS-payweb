from .inertia import key
from itertools import islice
import inspect
class SharedProps:
    def __init__(self,providers=(),*,max_providers=32,max_props=256):
        if type(max_providers) is not int or not 1<=max_providers<=256 or type(max_props) is not int or not 1<=max_props<=4096: raise ValueError("Invalid shared prop budget")
        self.providers=tuple(islice(providers,max_providers+1))
        if len(self.providers)>max_providers: raise ValueError("Provider budget exceeded")
        if not all(callable(p) and not inspect.iscoroutinefunction(p) for p in self.providers): raise TypeError("Synchronous provider callbacks required")
        self.max_props=max_props
    def __call__(self,request):
        result={}
        for provider in self.providers:
            values=provider(request)
            if inspect.iscoroutine(values):
                values.close()
                raise TypeError("Synchronous provider callbacks required")
            if not isinstance(values,dict) or any(not key(k) for k in values): raise ValueError("Invalid shared props")
            if result.keys() & values.keys(): raise ValueError("Duplicate shared prop")
            if len(result)+len(values)>self.max_props: raise ValueError("Shared prop budget exceeded")
            result.update(values)
        return result

    def count(self):
        return len(self.providers)

    def append(self,*providers):
        return SharedProps((*self.providers,*providers),max_providers=256,max_props=self.max_props)

    def prepend(self,*providers):
        return SharedProps((*providers,*self.providers),max_providers=256,max_props=self.max_props)

    def without(self,provider):
        return SharedProps(tuple(v for v in self.providers if v is not provider),max_providers=256,max_props=self.max_props)

    def with_budget(self,max_props):
        return SharedProps(self.providers,max_providers=256,max_props=max_props)

    def when(self,predicate,provider):
        return self.append(conditional_provider(predicate,provider))

    def namespace(self,name,provider):
        return self.append(namespace_provider(name,provider))

    def only(self,request,names):
        if not isinstance(names,(list,tuple)) or len(names)>256 or any(not key(n) for n in names): raise ValueError('Invalid names')
        values=self(request)
        return {n:values[n] for n in names if n in values}

    def except_props(self,request,names):
        if not isinstance(names,(list,tuple)) or len(names)>256 or any(not key(n) for n in names): raise ValueError('Invalid names')
        return {k:v for k,v in self(request).items() if k not in names}

    def require(self,request,*names):
        return require_props(self,request,names)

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
