from enum import Enum

def enum_value(enum_type, value, *, case_sensitive=True):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum):
        raise TypeError("Expected enum class")
    if isinstance(value,enum_type): return value
    if case_sensitive or not isinstance(value,str): return enum_type(value)
    matches=[m for m in enum_type if isinstance(m.value,str) and m.value.casefold()==value.casefold()]
    if len(matches)!=1: raise ValueError("Unknown or ambiguous enum value")
    return matches[0]


def enum_name(enum_type,value,*,case_sensitive=True):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum):raise TypeError("Expected enum class")
    if type(case_sensitive) is not bool or not isinstance(value,str):raise ValueError("Invalid enum name")
    if case_sensitive:
        try:return enum_type[value]
        except KeyError:raise ValueError("Unknown enum name") from None
    matches=[member for name,member in enum_type.__members__.items() if name.casefold()==value.casefold()]
    if len(matches)!=1:raise ValueError("Unknown or ambiguous enum name")
    return matches[0]


def enum_members(enum_type,*,aliases=False):
    if not isinstance(enum_type,type) or not issubclass(enum_type,Enum) or type(aliases) is not bool: raise ValueError('Invalid enum policy')
    return dict(enum_type.__members__) if aliases else {m.name:m for m in enum_type}


def enum_choices(enum_type):
    return tuple(m.value for m in enum_members(enum_type).values())


def enum_names(enum_type,*,aliases=False):
    return tuple(enum_members(enum_type,aliases=aliases))


def parse_enum(enum_type,value,*,by='value',case_sensitive=True):
    if type(case_sensitive) is not bool or by not in ('name','value'): raise ValueError('Invalid enum mode')
    return enum_name(enum_type,value,case_sensitive=case_sensitive) if by=='name' else enum_value(enum_type,value,case_sensitive=case_sensitive)


def enum_batch(enum_type,values,*,by='value',case_sensitive=True,distinct=False):
    if not isinstance(values,(list,tuple)) or len(values)>1000 or type(distinct) is not bool: raise ValueError('Invalid enum batch')
    rows=tuple(parse_enum(enum_type,v,by=by,case_sensitive=case_sensitive) for v in values)
    if distinct and len(set(rows))!=len(rows): raise ValueError('Duplicate enum member')
    return rows


def enum_or_default(enum_type,value,default,**options):
    fallback=parse_enum(enum_type,default,**options)
    return fallback if value is None else parse_enum(enum_type,value,**options)


def enum_fields(values,schema):
    if not isinstance(values,dict) or not isinstance(schema,dict) or len(schema)>1000: raise ValueError('Invalid enum schema')
    return {k:parse_enum(t,values[k]) for k,t in schema.items()}


def enum_require(enum_type,value,allowed,**options):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not allowed or len(allowed)>1000: raise ValueError('Invalid allowed members')
    choices={parse_enum(enum_type,v,**options) for v in allowed};member=parse_enum(enum_type,value,**options)
    if member not in choices: raise ValueError('Enum member not allowed')
    return member


def enum_alias_map(enum_type,aliases,value):
    members=enum_members(enum_type)
    if not isinstance(aliases,dict) or len(aliases)>1000 or any(not isinstance(k,str) or not k or v not in members for k,v in aliases.items()): raise ValueError('Invalid enum aliases')
    return members[aliases[value]] if isinstance(value,str) and value in aliases else enum_value(enum_type,value)


def enum_document(enum_type):
    return tuple({'name':n,'value':m.value,'aliases':tuple(k for k,v in enum_members(enum_type,aliases=True).items() if v is m and k!=n)} for n,m in enum_members(enum_type).items())


def enum_is_valid(enum_type,value,**options):
    try: parse_enum(enum_type,value,**options)
    except (ValueError,TypeError): return False
    return True


def enum_serialize(member,*,by='value'):
    if not isinstance(member,Enum) or by not in ('value','name'): raise ValueError('Invalid enum serialization')
    return member.value if by=='value' else member.name


def enum_rule(enum_type,**options):
    enum_members(enum_type)
    return lambda value:enum_is_valid(enum_type,value,**options)


def enum_choice_csv(enum_type,raw,*,maximum=100,**options):
    if not isinstance(raw,str) or len(raw)>8192 or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid choice list')
    rows=tuple(v.strip() for v in raw.split(',')) if raw else ()
    if len(rows)>maximum or any(not v for v in rows): raise ValueError('Invalid choices')
    return enum_batch(enum_type,rows,distinct=True,**options)


def enum_config_defaults(values,schema,defaults):
    if not isinstance(values,dict) or not isinstance(schema,dict) or not isinstance(defaults,dict) or not (values.keys()|defaults.keys())<=schema.keys(): raise ValueError('Invalid enum config')
    return enum_fields({**defaults,**values},schema)


def enum_config_document(values,*,by='value'):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError('Invalid enum configuration')
    return {k:enum_serialize(v,by=by) for k,v in values.items()}


def enum_config_changes(previous,current):
    a,b=map(enum_config_document,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':{k:(a[k],b[k]) for k in a.keys()&b.keys() if a[k]!=b[k]}}


def enum_allowed_rule(enum_type,allowed,**options):
    members=frozenset(enum_batch(enum_type,list(allowed),**options))
    def validate(value):
        try: return parse_enum(enum_type,value,**options) in members
        except (ValueError,TypeError): return False
    return validate


def enum_value_map(enum_type):
    return {k:v.value for k,v in enum_members(enum_type).items()}


def enum_transition(current,target,transitions):
    if not isinstance(current,Enum) or not isinstance(target,type(current)) or not isinstance(transitions,dict): raise ValueError('Invalid transition')
    if target not in transitions.get(current,()): raise ValueError('Transition denied')
    return target

def enum_transition_targets(current,transitions):
    if not isinstance(current,Enum) or not isinstance(transitions,dict): raise ValueError('Invalid transitions')
    rows=transitions.get(current,())
    if not isinstance(rows,(tuple,list,set,frozenset)) or any(not isinstance(v,type(current)) for v in rows): raise ValueError('Invalid transition target')
    return tuple(dict.fromkeys(rows))

def enum_can_transition(current,target,transitions):
    if not isinstance(target,type(current)) or not isinstance(current,Enum): return False
    return target in enum_transition_targets(current,transitions)

def enum_transition_path(current,targets,transitions):
    if not isinstance(targets,(list,tuple)) or len(targets)>1000: raise ValueError('Invalid path')
    for target in targets:
        if not enum_can_transition(current,target,transitions): raise ValueError('Transition denied')
        current=target
    return current

def enum_terminal_members(enum_type,transitions):
    return tuple(member for member in enum_members(enum_type).values() if not enum_transition_targets(member,transitions))

def enum_transition_sources(target,transitions):
    if not isinstance(target,Enum): raise ValueError('Expected enum member')
    return tuple(member for member in enum_members(type(target)).values() if enum_can_transition(member,target,transitions))

def enum_aliases_for(member):
    if not isinstance(member,Enum): raise TypeError('Expected member')
    return tuple(k for k,v in enum_members(type(member),aliases=True).items() if v is member and k!=member.name)

def enum_canonical_name(enum_type,name,*,case_sensitive=True):
    return enum_name(enum_type,name,case_sensitive=case_sensitive).name

def enum_batch_serialize(members,*,by='value'):
    if not isinstance(members,(list,tuple)) or len(members)>1000: raise ValueError('Invalid members')
    return tuple(enum_serialize(v,by=by) for v in members)

def enum_transition_report(current,transitions):
    targets=enum_transition_targets(current,transitions)
    return {'current':current.name,'targets':enum_batch_serialize(targets,by='name'),'terminal':not targets}

def enum_reachable_members(current,transitions):
    if not isinstance(current,Enum): raise ValueError('Expected enum member')
    seen={current};pending=[current];result=[]
    while pending:
        node=pending.pop(0)
        for target in enum_transition_targets(node,transitions):
            if target not in seen:
                seen.add(target);pending.append(target);result.append(target)
            if len(seen)>1000: raise ValueError('Transition graph exceeds budget')
    return tuple(result)
