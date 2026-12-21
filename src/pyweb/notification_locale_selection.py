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
