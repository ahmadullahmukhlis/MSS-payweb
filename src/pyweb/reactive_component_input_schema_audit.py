def permissive_actions(components):
    result=[]
    for name,(_,_,actions) in components.components.items():
        for action,(schema,_) in actions.items():
            if schema.model_config.get("extra")!="forbid":result.append((name,action))
    return sorted(result)
def require_strict_schemas(components):
    if permissive_actions(components):raise RuntimeError("Reactive action schemas must forbid extra fields")

def action_schema_inventory(components):
    rows=components.components
    if not isinstance(rows,dict) or len(rows)>1000:raise ValueError('Invalid components')
    result={}
    for name,(_,_,actions) in rows.items():
        if not isinstance(name,str) or not isinstance(actions,dict) or len(actions)>100:raise ValueError('Invalid actions')
        for action,(schema,_) in actions.items():
            if not isinstance(action,str) or not callable(getattr(schema,'model_json_schema',None)):raise ValueError('Invalid schema')
            result[(name,action)]=schema
    return result

def action_schema_report(components):
    return {k:{'strict':v.model_config.get('extra')=='forbid','fields':tuple(sorted(v.model_fields)),'required':tuple(sorted(n for n,f in v.model_fields.items() if f.is_required()))} for k,v in action_schema_inventory(components).items()}

def action_schema_validate_input(components,name,action,payload):
    rows=action_schema_inventory(components)
    if (name,action) not in rows:raise LookupError('Action unavailable')
    schema=rows[(name,action)]
    if schema.model_config.get('extra')!='forbid':raise ValueError('Strict schema required')
    return schema.model_validate(payload,strict=True)

def action_schema_documents(components):
    return [{'component':k[0],'action':k[1],'schema':v.model_json_schema()} for k,v in sorted(action_schema_inventory(components).items())]

def action_schema_digest(components):
    import hashlib,json
    return hashlib.sha256(json.dumps(action_schema_documents(components),sort_keys=True,allow_nan=False).encode()).hexdigest()

def action_schema_changes(before,after):
    a,b=({(v['component'],v['action']):v['schema'] for v in action_schema_documents(c)} for c in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def action_schema_require_unchanged(before,after):
    report=action_schema_changes(before,after)
    if report['removed'] or report['changed']:raise ValueError('Action schema changed')
    return report

def action_schema_require_fields(components,name,action,fields):
    rows=action_schema_report(components)
    if (name,action) not in rows or not isinstance(fields,(list,tuple)) or not set(fields)<=set(rows[(name,action)]['required']):raise ValueError('Required action fields missing')
    return rows[(name,action)]

def action_schema_release_gate(components,expected):
    import hmac
    require_strict_schemas(components)
    if not isinstance(expected,str) or not hmac.compare_digest(action_schema_digest(components),expected):raise ValueError('Action schema mismatch')
    return action_schema_report(components)

def action_schema_authorized_input(components,name,action,payload,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name,action) is not True:raise PermissionError('Action denied')
    return action_schema_validate_input(components,name,action,payload)
