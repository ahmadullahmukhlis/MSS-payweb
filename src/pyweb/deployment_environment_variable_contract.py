import re
def verify_environment(environ,required,*,nonempty=True):
    names=tuple(required)
    if not names or len(set(names))!=len(names) or any(not isinstance(n,str) or not re.fullmatch("[A-Z_][A-Z0-9_]*",n) for n in names):raise ValueError("Invalid environment contract")
    missing=[name for name in names if name not in environ or (nonempty and not str(environ[name]).strip())]
    if missing:raise RuntimeError("Missing required environment variables: "+", ".join(sorted(missing)))
    return True

def validate_name(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,127}",name):raise ValueError("Invalid variable name")
    return name

def validate_schema(schema):
    if not isinstance(schema,dict) or not 1<=len(schema)<=100:raise ValueError("Invalid environment schema")
    for name,rule in schema.items():
        validate_name(name)
        if not isinstance(rule,(list,tuple)) or len(rule)!=2 or rule[0] not in ("string","integer","boolean") or type(rule[1]) is not bool:raise ValueError("Invalid variable rule")
    return {k:tuple(v) for k,v in schema.items()}

def parse_value(value,kind):
    if not isinstance(value,str) or not 1<=len(value)<=16384 or not value.strip() or "\x00" in value:raise ValueError("Invalid environment value")
    if kind=="string":return value
    if kind=="boolean" and value in ("true","false","1","0"):return value in ("true","1")
    if kind=="integer" and re.fullmatch(r"-?(0|[1-9][0-9]{0,18})",value):
        number=int(value)
        if -(2**63)<=number<2**63:return number
    raise ValueError("Invalid environment value")

def environment_report(environ,schema):
    missing=[];invalid=[];present=[]
    for name,(kind,required) in validate_schema(schema).items():
        if name not in environ:
            if required:missing.append(name)
            continue
        try:parse_value(environ[name],kind)
        except ValueError:invalid.append(name)
        else:present.append(name)
    return {"ready":not missing and not invalid,"missing":tuple(missing),"invalid":tuple(invalid),"present":tuple(present)}

def require_environment(environ,schema):
    report=environment_report(environ,schema)
    if not report["ready"]:raise RuntimeError("Environment contract failed")
    return report

def load_environment(environ,schema):
    schema=validate_schema(schema);require_environment(environ,schema)
    return {k:parse_value(environ[k],kind) for k,(kind,_) in schema.items() if k in environ}

def required_names(schema):
    return tuple(k for k,(_,required) in validate_schema(schema).items() if required)

def merge_schemas(*schemas):
    if not 1<=len(schemas)<=20:raise ValueError("Invalid schema selection")
    merged={}
    for schema in schemas:
        for k,v in validate_schema(schema).items():
            if k in merged and merged[k]!=v:raise ValueError("Conflicting variable rule")
            merged[k]=v
    return validate_schema(merged)

def schema_changes(previous,current):
    a,b=map(validate_schema,(previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def require_port(environ,*,name="PORT"):
    value=load_environment(environ,{validate_name(name):("integer",True)})[name]
    if not 1<=value<=65535:raise ValueError("Invalid port")
    return value

def optional_names(schema):
    return tuple(k for k,(_,required) in validate_schema(schema).items() if not required)

def environment_missing(environ,schema):
    return environment_report(environ,schema)['missing']

def environment_invalid(environ,schema):
    return environment_report(environ,schema)['invalid']

def environment_present(environ,schema):
    return environment_report(environ,schema)['present']

def environment_schema_digest(schema):
    import hashlib,json
    return hashlib.sha256(json.dumps(validate_schema(schema),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def environment_schema_select(schema,names):
    rows=validate_schema(schema)
    if not isinstance(names,(tuple,list)) or not names or len(names)>100 or any(not isinstance(k,str) or k not in rows for k in names): raise ValueError('Invalid selection')
    return {k:rows[k] for k in names}

def environment_with_defaults(environ,schema,defaults):
    schema=validate_schema(schema)
    if not isinstance(defaults,dict) or not defaults.keys()<=schema.keys(): raise ValueError('Invalid defaults')
    for k,v in defaults.items(): parse_value(v,schema[k][0])
    return load_environment({**defaults,**{k:environ[k] for k in schema if k in environ}},schema)

def environment_readiness_fleet(environments,schema):
    schema=validate_schema(schema)
    if not isinstance(environments,dict) or not 1<=len(environments)<=100 or any(not isinstance(k,str) or not k for k in environments): raise ValueError('Invalid fleet')
    return {k:environment_report(v,schema) for k,v in environments.items()}

def environment_require_fleet(environments,schema):
    rows=environment_readiness_fleet(environments,schema)
    if any(not v['ready'] for v in rows.values()): raise RuntimeError('Environment fleet not ready')
    return rows

def environment_schema_compatible(previous,current):
    a,b=map(validate_schema,(previous,current))
    return all(k in b and a[k][0]==b[k][0] and (a[k][1] or not b[k][1]) for k in a) and all(not b[k][1] for k in b.keys()-a.keys())
