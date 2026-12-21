def choice_list(value, allowed, *, separator=",", maximum=100):
    if not isinstance(value,str) or not isinstance(separator,str) or not separator or type(maximum) is not int or maximum<1:
        raise ValueError("Invalid list configuration")
    if len(value)>1048576:raise ValueError('Configuration exceeds byte-independent character budget')
    choices=tuple(x.strip() for x in value.split(separator, maximum)) if value.strip() else ()
    if len(choices)>maximum or any(not x or x not in allowed for x in choices) or len(set(choices))!=len(choices):
        raise ValueError("Invalid choices")
    return choices


def choice_policy(allowed,*,required=(),maximum=100):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not isinstance(required,(list,tuple,set,frozenset)) or type(maximum) is not int or not 1<=maximum<=1000 or len(allowed)>1000 or any(not isinstance(v,str) or not v or v.strip()!=v for v in (*allowed,*required)): raise ValueError('Invalid choices policy')
    a,b=frozenset(allowed),frozenset(required)
    if not b<=a or len(b)>maximum: raise ValueError('Invalid required choices')
    return a,b


def require_choices(value,allowed,*,required=(),maximum=100):
    a,b=choice_policy(allowed,required=required,maximum=maximum);rows=choice_list(value,a,maximum=maximum)
    if not b<=set(rows): raise ValueError('Required choice missing')
    return rows


def format_choices(values,allowed,*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum)
    if not isinstance(values,(list,tuple)) or len(values)>maximum or any(not isinstance(v,str) or ',' in v for v in values): raise ValueError('Invalid choices')
    raw=','.join(values)
    if choice_list(raw,a,maximum=maximum)!=tuple(values): raise ValueError('Invalid choice serialization')
    return raw


def choice_defaults(value,allowed,defaults=(),*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum)
    if value is None: return choice_list(format_choices(defaults,a,maximum=maximum),a,maximum=maximum)
    return choice_list(value,a,maximum=maximum)


def choice_aliases(value,aliases,allowed,*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum)
    if not isinstance(aliases,dict) or len(aliases)>1000 or any(not isinstance(k,str) or not k or ',' in k or k in a or not isinstance(v,str) or v not in a for k,v in aliases.items()): raise ValueError('Invalid aliases')
    rows=choice_list(value,a|aliases.keys(),maximum=maximum);resolved=tuple(aliases.get(v,v) for v in rows)
    if len(set(resolved))!=len(resolved): raise ValueError('Duplicate resolved choice')
    return resolved


def choice_union(left,right,allowed,*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum)
    return format_choices(tuple(dict.fromkeys((*choice_list(left,a,maximum=maximum),*choice_list(right,a,maximum=maximum)))),a,maximum=maximum)


def choice_exclusive(value,allowed,groups,*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum);rows=choice_list(value,a,maximum=maximum)
    if not isinstance(groups,(list,tuple)) or len(groups)>100: raise ValueError('Invalid groups')
    for group in groups:
        _,g=choice_policy(a,required=group,maximum=1000)
        if len(g&set(rows))>1: raise ValueError('Mutually exclusive choices')
    return rows


def choice_dependencies(value,allowed,dependencies,*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum);rows=choice_list(value,a,maximum=maximum)
    if not isinstance(dependencies,dict) or len(dependencies)>1000 or not dependencies.keys()<=a: raise ValueError('Invalid dependencies')
    for k,needs in dependencies.items():
        _,required=choice_policy(a,required=needs,maximum=1000)
        if k in rows and not required<=set(rows): raise ValueError('Choice dependency missing')
    return rows


def choice_fields(values,policies):
    if not isinstance(values,dict) or not isinstance(policies,dict) or len(policies)>1000: raise ValueError('Invalid configuration mapping')
    return {k:require_choices(values[k],**policy) for k,policy in policies.items()}


def choice_changes(before,after,allowed,*,maximum=100):
    a,_=choice_policy(allowed,maximum=maximum);x,y=map(lambda v:set(choice_list(v,a,maximum=maximum)),(before,after))
    return {'added':tuple(sorted(y-x)),'removed':tuple(sorted(x-y))}
