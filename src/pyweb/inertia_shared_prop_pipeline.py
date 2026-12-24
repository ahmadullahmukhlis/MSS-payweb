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
        self.max_providers=max_providers
    def __call__(self,request):
        result={}
        for provider in self.providers:
            from .orm_tools import sync_call
            values=sync_call(provider,request)
            if not isinstance(values,dict) or any(not key(k) for k in values): raise ValueError("Invalid shared props")
            if result.keys() & values.keys(): raise ValueError("Duplicate shared prop")
            if len(result)+len(values)>self.max_props: raise ValueError("Shared prop budget exceeded")
            result.update(values)
        return result

    def count(self):
        return len(self.providers)

    def append(self,*providers):
        return SharedProps((*self.providers,*providers),max_providers=self.max_providers,max_props=self.max_props)

    def prepend(self,*providers):
        return SharedProps((*providers,*self.providers),max_providers=self.max_providers,max_props=self.max_props)

    def without(self,provider):
        return SharedProps(tuple(v for v in self.providers if v is not provider),max_providers=self.max_providers,max_props=self.max_props)

    def with_budget(self,max_props):
        return SharedProps(self.providers,max_providers=self.max_providers,max_props=max_props)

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
        from .orm_tools import sync_call
        result=sync_call(predicate,request)
        if type(result) is not bool:raise ValueError("Predicate must return bool")
        return sync_call(provider,request) if result else {}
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


def validated_provider(provider,validators,*,required=()):
    from .orm_tools import sync_call
    if not callable(provider) or not isinstance(validators,dict) or len(validators)>256 or any(not key(n) or not callable(v) for n,v in validators.items()) or not isinstance(required,(tuple,list)) or not set(required)<=validators.keys(): raise ValueError('Invalid provider contract')
    checks=dict(validators);required=tuple(required)
    def resolve(request):
        values=sync_call(provider,request)
        if not isinstance(values,dict) or not set(required)<=values.keys() or not values.keys()<=checks.keys(): raise ValueError('Shared prop schema mismatch')
        if any(sync_call(checks[k],v) is not True for k,v in values.items()): raise ValueError('Invalid shared prop')
        return values
    return resolve


def default_provider(values):
    from copy import deepcopy
    if not isinstance(values,dict) or len(values)>256 or any(not key(k) for k in values): raise ValueError('Invalid static shared props')
    snapshot=deepcopy(values)
    return lambda request:deepcopy(snapshot)


def transform_provider(provider,transforms):
    from .orm_tools import sync_call
    if not callable(provider) or not isinstance(transforms,dict) or len(transforms)>256 or any(not key(k) or not callable(v) for k,v in transforms.items()): raise ValueError('Invalid transforms')
    transforms=dict(transforms)
    def resolve(request):
        values=SharedProps([provider])(request)
        return {k:sync_call(transforms[k],v) if k in transforms else v for k,v in values.items()}
    return resolve


def exclude_provider(provider,names):
    if not callable(provider) or not isinstance(names,(tuple,list)) or len(names)>256 or any(not key(k) for k in names): raise ValueError('Invalid exclusions')
    excluded=frozenset(names)
    return lambda request:{k:v for k,v in SharedProps([provider])(request).items() if k not in excluded}


def rename_provider(provider,aliases):
    if not callable(provider) or not isinstance(aliases,dict) or len(aliases)>256 or any(not key(k) or not key(v) for k,v in aliases.items()): raise ValueError('Invalid aliases')
    aliases=dict(aliases)
    def resolve(request):
        result={}
        for k,v in SharedProps([provider])(request).items():
            name=aliases.get(k,k)
            if name in result: raise ValueError('Duplicate alias')
            result[name]=v
        return result
    return resolve


def authorized_provider(provider,authorize):
    from .orm_tools import sync_call
    if not callable(provider) or not callable(authorize): raise TypeError('Expected callbacks')
    def resolve(request):
        if sync_call(authorize,request) is not True: return {}
        return SharedProps([provider])(request)
    return resolve


def bounded_json_provider(provider,*,max_bytes=65536):
    import json
    if not callable(provider) or type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid provider budget')
    def resolve(request):
        values=SharedProps([provider])(request)
        if len(json.dumps(values,allow_nan=False,separators=(',',':')).encode())>max_bytes: raise ValueError('Shared props exceed budget')
        return values
    return resolve


def fallback_provider(provider,defaults):
    fallback=default_provider(defaults)
    if not callable(provider): raise TypeError('Expected provider')
    return lambda request:{**fallback(request),**SharedProps([provider])(request)}


def provider_contract_report(provider,request,*,allowed,required=()):
    if not isinstance(allowed,(tuple,list)) or not isinstance(required,(tuple,list)) or any(not key(k) for k in (*allowed,*required)) or not set(required)<=set(allowed): raise ValueError('Invalid provider contract')
    values=SharedProps([provider])(request)
    return {'missing':tuple(sorted(set(required)-values.keys())),'unexpected':tuple(sorted(values.keys()-set(allowed)))}


def merge_page_props(pipeline,request,props):
    if not isinstance(pipeline,SharedProps) or not isinstance(props,dict) or any(not key(k) for k in props): raise ValueError('Invalid page props')
    shared=pipeline(request)
    if shared.keys()&props.keys() or len(shared)+len(props)>pipeline.max_props: raise ValueError('Page prop collision or budget exceeded')
    return {**shared,**props}

def provider_graph_order(providers,dependencies):
    if not isinstance(providers,dict) or not 1<=len(providers)<=100 or any(not key(k) or not callable(v) for k,v in providers.items()) or not isinstance(dependencies,dict) or providers.keys()!=dependencies.keys():raise ValueError('Invalid provider graph')
    pending={}
    for k,v in dependencies.items():
        if not isinstance(v,(tuple,list)) or len(v)>100 or len(set(v))!=len(v) or not set(v)<=providers.keys():raise ValueError('Invalid dependency')
        pending[k]=set(v)
    order=[]
    while pending:
        ready=[k for k,v in pending.items() if not v]
        if not ready:raise ValueError('Provider cycle')
        for k in ready:del pending[k];order.append(k)
        for v in pending.values():v.difference_update(ready)
    return tuple(order)

def provider_graph_resolve(providers,dependencies,request,*,max_props=256):
    from .orm_tools import sync_call
    from types import MappingProxyType
    if type(max_props) is not int or not 1<=max_props<=4096:raise ValueError('Invalid budget')
    order=provider_graph_order(providers,dependencies)
    providers=dict(providers);dependencies={k:tuple(v) for k,v in dependencies.items()}
    result={};outputs={}
    for k in order:
        context={p:v for dep in dependencies[k] for p,v in outputs[dep].items()}
        values=sync_call(providers[k],request,MappingProxyType(context))
        if not isinstance(values,dict) or any(not key(n) for n in values) or values.keys()&result.keys() or len(values)+len(result)>max_props:raise ValueError('Invalid graph props')
        outputs[k]=dict(values);result.update(values)
    return result

def provider_graph_pipeline(providers,dependencies,*,max_props=256):
    provider_graph_order(providers,dependencies);providers=dict(providers);dependencies={k:tuple(v) for k,v in dependencies.items()}
    return SharedProps([lambda request:provider_graph_resolve(providers,dependencies,request,max_props=max_props)],max_props=max_props)

def provider_graph_ancestors(providers,dependencies,name):
    order=provider_graph_order(providers,dependencies)
    if name not in providers:raise KeyError(name)
    seen=set();pending=list(dependencies[name])
    while pending:
        k=pending.pop()
        if k not in seen:seen.add(k);pending.extend(dependencies[k])
    return tuple(k for k in order if k in seen)

def provider_graph_subset(providers,dependencies,names):
    order=provider_graph_order(providers,dependencies)
    if not isinstance(names,(tuple,list)) or not names or not set(names)<=providers.keys():raise ValueError('Unknown providers')
    selected=set(names)
    for k in names:selected.update(provider_graph_ancestors(providers,dependencies,k))
    return {k:providers[k] for k in order if k in selected},{k:tuple(dependencies[k]) for k in order if k in selected}

def provider_graph_resolve_subset(providers,dependencies,names,request,**options):
    a,b=provider_graph_subset(providers,dependencies,names)
    return provider_graph_resolve(a,b,request,**options)

def provider_graph_levels(providers,dependencies):
    levels={}
    for k in provider_graph_order(providers,dependencies):levels[k]=1+max((levels[v] for v in dependencies[k]),default=-1)
    return tuple(tuple(k for k,v in levels.items() if v==i) for i in range(max(levels.values())+1))

def provider_graph_report(providers,dependencies):
    order=provider_graph_order(providers,dependencies)
    return {'order':order,'levels':provider_graph_levels(providers,dependencies),'edges':sum(map(len,dependencies.values()))}

def provider_graph_require_depth(providers,dependencies,maximum):
    if type(maximum) is not int or maximum<1 or len(provider_graph_levels(providers,dependencies))>maximum:raise ValueError('Graph depth exceeded')
    return provider_graph_order(providers,dependencies)

def provider_graph_authorized(providers,dependencies,request,*,authorize,max_props=256):
    from .orm_tools import sync_call
    order=provider_graph_order(providers,dependencies)
    providers=dict(providers);dependencies={k:tuple(v) for k,v in dependencies.items()}
    if not callable(authorize) or any(sync_call(authorize,request,k) is not True for k in order):raise PermissionError('Provider graph denied')
    return provider_graph_resolve(providers,dependencies,request,max_props=max_props)
