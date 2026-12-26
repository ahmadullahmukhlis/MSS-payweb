import re

def resolve_locale(preferred, available, *, default):
    def normalize(value):
        if not isinstance(value,str) or len(value)>128 or not re.fullmatch(r"[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{1,8})*",value):
            raise ValueError("Invalid locale")
        return value.replace("_","-").lower()
    if isinstance(available,(str,bytes)): raise TypeError("Expected locale collection")
    choices={}
    from itertools import islice
    values=tuple(islice(available,257))
    if len(values)>256:raise ValueError('Too many locales')
    for value in values:
        key=normalize(value)
        if key in choices: raise ValueError("Duplicate locale")
        choices[key]=value
    fallback=normalize(default)
    if fallback not in choices: raise ValueError("Default unavailable")
    if preferred is None: return choices[fallback]
    key=normalize(preferred)
    while key:
        if key in choices: return choices[key]
        key=key.rpartition("-")[0]
    return choices[fallback]


def locale_key(value):
    if not isinstance(value,str) or len(value)>128 or not re.fullmatch(r'[A-Za-z]{2,8}(?:[-_][A-Za-z0-9]{1,8})*',value): raise ValueError('Invalid locale')
    return value.replace('_','-').lower()


def locale_catalog(available):
    from itertools import islice
    if isinstance(available,(str,bytes)): raise ValueError('Expected locale collection')
    rows=tuple(islice(available,257));result={}
    if not 1<=len(rows)<=256: raise ValueError('Invalid locales')
    for value in rows:
        key=locale_key(value)
        if key in result: raise ValueError('Duplicate locale')
        result[key]=value
    return result


def locale_chain(value):
    key=locale_key(value);rows=[]
    while key: rows.append(key);key=key.rpartition('-')[0]
    return tuple(rows)


def match_locale(preferred,available):
    choices=locale_catalog(available)
    return next((choices[k] for k in locale_chain(preferred) if k in choices),None)


def resolve_locale_preferences(preferences,available,*,default):
    from itertools import islice
    choices=locale_catalog(available);fallback=choices.get(locale_key(default))
    if fallback is None or isinstance(preferences,(str,bytes)): raise ValueError('Invalid preferences')
    rows=tuple(islice(preferences,33))
    if len(rows)>32: raise ValueError('Too many preferences')
    chains=tuple(locale_chain(v) for v in rows)
    return next((choices[k] for chain in chains for k in chain if k in choices),fallback)


def locale_language_groups(available):
    groups={}
    for key,value in locale_catalog(available).items(): groups.setdefault(key.split('-')[0],[]).append(value)
    return {k:tuple(v) for k,v in groups.items()}


def locale_resolution_report(preferred,available,*,default):
    choices=locale_catalog(available);value=resolve_locale(preferred,choices.values(),default=default)
    return {'locale':value,'reason':'default' if preferred is None or not match_locale(preferred,choices.values()) else 'exact' if locale_key(preferred)==locale_key(value) else 'parent'}


def locale_missing(required,available):
    wanted=locale_catalog(required);choices=locale_catalog(available)
    return tuple(v for k,v in wanted.items() if k not in choices)


def locale_changes(before,after):
    a,b=map(locale_catalog,(before,after))
    return {'added':tuple(b[k] for k in b if k not in a),'removed':tuple(a[k] for k in a if k not in b)}


def localized_payload(payloads,preferences,*,default):
    if not isinstance(payloads,dict): raise ValueError('Expected localized mapping')
    name=resolve_locale_preferences(preferences,payloads,default=default)
    return {'locale':name,'payload':payloads[name]}

def locale_require(value,available):
    choices=locale_catalog(available)
    key=locale_key(value)
    if key not in choices:
        raise ValueError("Locale unavailable")
    return choices[key]


def locale_common(left,right):
    a,b=map(locale_catalog,(left,right))
    return tuple(v for key,v in a.items() if key in b)


def locale_union(left,right):
    a,b=map(locale_catalog,(left,right))
    return tuple({**b,**a}.values())


def locale_exclude(available,excluded):
    choices=locale_catalog(available)
    removed=locale_catalog(excluded)
    return tuple(v for key,v in choices.items() if key not in removed)


def locale_language(value):
    return locale_key(value).split("-")[0]


def locale_same_language(left,right):
    return locale_language(left)==locale_language(right)


def locale_payload_catalog(payloads,*,required=()):
    from collections.abc import Mapping
    from copy import deepcopy
    if not isinstance(payloads,Mapping):
        raise ValueError("Expected payload mapping")
    choices=locale_catalog(payloads)
    if isinstance(required,(str,bytes)) or not isinstance(required,(tuple,list)) or len(required)>256:
        raise ValueError("Invalid required locale list")
    if any(locale_key(v) not in choices for v in required):
        raise ValueError("Missing required locales")
    return {key:deepcopy(payloads[name]) for key,name in choices.items()}


def localized_delivery_plan(payloads,recipients,*,default):
    from itertools import islice
    from copy import deepcopy
    catalog=locale_payload_catalog(payloads)
    rows=tuple(islice(recipients,1001))
    if len(rows)>1000 or any(not isinstance(row,(list,tuple)) or len(row)!=2 or not isinstance(row[0],str) or not row[0] for row in rows):
        raise ValueError("Invalid recipient inventory")
    if len({row[0] for row in rows})!=len(rows):
        raise ValueError("Duplicate recipient")
    return {identifier:{"locale":locale,"payload":deepcopy(catalog[locale])} for identifier,preferred in rows for locale in [resolve_locale(preferred,catalog,default=default)]}


def localized_delivery_groups(payloads,recipients,*,default):
    groups={}
    for identifier,row in localized_delivery_plan(payloads,recipients,default=default).items():
        groups.setdefault(row["locale"],[]).append(identifier)
    return {key:tuple(values) for key,values in groups.items()}


def localized_render(payloads,preferences,render,*,default):
    if not callable(render):
        raise TypeError("Expected renderer")
    from copy import deepcopy
    result=localized_payload(payloads,preferences,default=default)
    return {"locale":result["locale"],"payload":render(deepcopy(result["payload"]))}

def locale_fallback_policy(available,default,overrides):
    choices=locale_catalog(available);default=locale_require(default,choices.values())
    if not isinstance(overrides,dict) or len(overrides)>256:raise ValueError("Invalid overrides")
    result={}
    for key,value in overrides.items():
        key=locale_key(key)
        if key in result:raise ValueError("Duplicate override")
        result[key]=locale_require(value,choices.values())
    return {"available":tuple(choices.values()),"default":default,"overrides":result}

def locale_policy_resolve(preferred,policy):
    policy=locale_fallback_policy(**policy)
    if preferred is not None:
        for key in locale_chain(preferred):
            if key in policy["overrides"]:return policy["overrides"][key]
            match=locale_catalog(policy["available"]).get(key)
            if match is not None:return match
    return policy["default"]

def locale_policy_preferences(preferences,policy):
    from itertools import islice
    policy=locale_fallback_policy(**policy)
    if isinstance(preferences,(str,bytes)):raise ValueError("Expected preferences")
    rows=tuple(islice(preferences,33))
    if len(rows)>32:raise ValueError("Too many preferences")
    choices=locale_catalog(policy["available"])
    for preferred in rows:
        for key in locale_chain(preferred):
            if key in policy["overrides"]:return policy["overrides"][key]
            if key in choices:return choices[key]
    return policy["default"]

def locale_policy_report(preferred,policy):
    policy=locale_fallback_policy(**policy);result=locale_policy_resolve(preferred,policy)
    reason="default"
    if preferred is not None:
        choices=locale_catalog(policy["available"])
        for key in locale_chain(preferred):
            if key in policy["overrides"]:reason="override";break
            if key in choices:reason="exact" if key==locale_key(preferred) else "parent";break
    return {"locale":result,"reason":reason}

def locale_policy_payload(payloads,preferred,policy):
    from copy import deepcopy
    policy=locale_fallback_policy(**policy)
    catalog=locale_payload_catalog(payloads,required=policy["available"])
    value=locale_policy_resolve(preferred,policy)
    return {"locale":value,"payload":deepcopy(catalog[locale_key(value)])}

def locale_policy_batch(recipients,policy):
    from itertools import islice
    rows=tuple(islice(recipients,1001))
    if len(rows)>1000:raise ValueError("Too many recipients")
    result={}
    for identity,preferred in rows:
        if not isinstance(identity,str) or not identity or identity in result:raise ValueError("Invalid recipient")
        result[identity]=locale_policy_report(preferred,policy)
    return result

def locale_policy_counts(recipients,policy):
    from collections import Counter
    return dict(Counter(r["locale"] for r in locale_policy_batch(recipients,policy).values()))

def locale_policy_changes(previous,current):
    a,b=map(lambda v:locale_fallback_policy(**v),(previous,current))
    return {"default_changed":a["default"]!=b["default"],"locales":locale_changes(a["available"],b["available"]),"overrides_changed":tuple(sorted(k for k in a["overrides"].keys()|b["overrides"].keys() if a["overrides"].get(k)!=b["overrides"].get(k)))}

def locale_policy_render(payloads,preferred,policy,render):
    from .orm_tools import sync_call
    row=locale_policy_payload(payloads,preferred,policy)
    return {"locale":row["locale"],"payload":sync_call(render,row["payload"])}

def locale_policy_require_override(policy,source):
    policy=locale_fallback_policy(**policy)
    key=locale_key(source)
    if key not in policy["overrides"]:raise LookupError("Locale override missing")
    return policy["overrides"][key]


def locale_resolution_trace(preferences,available,*,default):
    from itertools import islice
    if isinstance(preferences,(str,bytes)): raise ValueError('Invalid preferences')
    rows=tuple(islice(preferences,33));choices=locale_catalog(available)
    if len(rows)>32: raise ValueError('Too many preferences')
    fallback=locale_require(default,choices.values());chains=[locale_chain(v) for v in rows]
    for i,chain in enumerate(chains):
        for k in chain:
            if k in choices:return {'locale':choices[k],'preference':i,'reason':'exact' if k==chain[0] else 'parent'}
    return {'locale':fallback,'preference':None,'reason':'default'}

def locale_require_translation(preferences,available,*,default):
    result=locale_resolution_trace(preferences,available,default=default)
    if result['reason']=='default':raise ValueError('Translation unavailable')
    return result['locale']

def locale_payload_fields(payloads,fields):
    from collections.abc import Mapping
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields):raise ValueError('Invalid fields')
    catalog=locale_payload_catalog(payloads)
    if any(not isinstance(v,Mapping) or not set(fields)<=v.keys() for v in catalog.values()):raise ValueError('Missing translation field')
    return catalog

def locale_payload_project(payloads,fields):
    return {k:{f:v[f] for f in fields} for k,v in locale_payload_fields(payloads,fields).items()}

def locale_payload_merge(base,overrides):
    from collections.abc import Mapping
    a,b=map(locale_payload_catalog,(base,overrides))
    if any(not isinstance(v,Mapping) for v in (*a.values(),*b.values())): raise ValueError('Expected mapping payloads')
    return {k:{**a.get(k,{}),**b.get(k,{})} for k in sorted(a.keys()|b.keys())}

def locale_payload_differences(before,after):
    a,b=map(locale_payload_catalog,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def localized_delivery_counts(payloads,recipients,*,default):
    return {k:len(v) for k,v in localized_delivery_groups(payloads,recipients,default=default).items()}

def localized_delivery_batches(payloads,recipients,*,default,batch_size=100):
    if type(batch_size) is not int or not 1<=batch_size<=1000:raise ValueError('Invalid batch size')
    groups=localized_delivery_groups(payloads,recipients,default=default)
    return tuple({'locale':k,'recipients':v[i:i+batch_size]} for k,v in groups.items() for i in range(0,len(v),batch_size))

def localized_delivery_authorized(payloads,recipients,authorize,*,default):
    from .orm_tools import sync_call
    if not callable(authorize):raise TypeError('Expected authorization')
    plan=localized_delivery_plan(payloads,recipients,default=default)
    return {k:v for k,v in plan.items() if sync_call(authorize,k,v['locale']) is True}

def localized_render_delivery(payloads,recipients,render,*,default):
    from .orm_tools import sync_call
    if not callable(render):raise TypeError('Expected renderer')
    return {k:{'locale':v['locale'],'payload':sync_call(render,k,v['locale'],v['payload'])} for k,v in localized_delivery_plan(payloads,recipients,default=default).items()}


async def async_localized_render_delivery(payloads,recipients,render,*,default,authorize):
    """Authorize the entire locale plan before rendering any recipient."""
    from inspect import isawaitable
    if not callable(render) or not callable(authorize):
        raise TypeError("Expected renderer and authorization")
    plan=localized_delivery_plan(payloads,recipients,default=default)
    for identifier,row in plan.items():
        decision=authorize(identifier,row["locale"])
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Notification denied")
    output={}
    for identifier,row in plan.items():
        result=render(identifier,row["locale"],row["payload"])
        if isawaitable(result):result=await result
        output[identifier]={"locale":row["locale"],"payload":result}
    return output
