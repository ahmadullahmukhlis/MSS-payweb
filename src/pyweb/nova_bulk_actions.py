"""Apply one registered action to a bounded selection within a single transaction."""
from fastapi import HTTPException
from pydantic import ValidationError
from .nova_actions import RecordActions

def execute_bulk(service,user,name,action,identities,data):
    if not isinstance(service,RecordActions):raise TypeError("RecordActions required")
    if user is None:raise HTTPException(403,"Action denied")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid selection")
    definition=service.actions.get((name,action))
    if definition is None:raise HTTPException(404,"Action unavailable")
    if not isinstance(data,dict) or set(data)-definition.schema.model_fields.keys():
        raise HTTPException(422,"Invalid action data")
    try:validated=definition.schema.model_validate(data,strict=True)
    except ValidationError:raise HTTPException(422,"Invalid action data") from None
    with service.resources.db.transaction() as s:
        for identity in sorted(identities):
            _,row=service._record(s,user,name,identity,"action:"+action,lock=True)
            if definition.authorize(user,row) is not True:raise HTTPException(403,"Action denied")
            definition.handler(s,row,validated.model_copy(deep=True))
            s.flush()
    return {"completed":len(identities)}

def bulk_identities(identities):
    if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):raise ValueError('Invalid selection')
    return tuple(sorted(identities))

def bulk_action_definition(service,name,action):
    if not isinstance(service,RecordActions):raise TypeError('RecordActions required')
    if not isinstance(name,str) or not isinstance(action,str) or (name,action) not in service.actions:raise HTTPException(404,'Action unavailable')
    return service.actions[(name,action)]

def bulk_action_payload(service,name,action,data):
    definition=bulk_action_definition(service,name,action)
    if not isinstance(data,dict) or set(data)-definition.schema.model_fields.keys():raise HTTPException(422,'Invalid action data')
    try:return definition.schema.model_validate(data,strict=True).model_dump(mode='json')
    except ValidationError:raise HTTPException(422,'Invalid action data') from None

def bulk_action_plan(service,name,action,identities,data):
    return {'resource':name,'action':action,'identities':bulk_identities(identities),'data':bulk_action_payload(service,name,action,data)}

def bulk_plan_digest(service,name,action,identities,data):
    import hashlib,json
    return hashlib.sha256(json.dumps(bulk_action_plan(service,name,action,identities,data),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def bulk_selection_changes(before,after):
    a,b=map(lambda v:set(bulk_identities(v)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def bulk_selection_budget(identities,maximum):
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError('Invalid selection budget')
    rows=bulk_identities(identities)
    if len(rows)>maximum:raise ValueError('Selection exceeds budget')
    return rows

def bulk_confirmed_execute(service,user,name,action,identities,data,*,expected):
    import hmac
    rows=bulk_identities(identities)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(bulk_plan_digest(service,name,action,rows,data),expected):raise ValueError('Bulk action plan changed')
    return execute_bulk(service,user,name,action,rows,data)

def bulk_plan_report(service,name,action,identities,data):
    plan=bulk_action_plan(service,name,action,identities,data)
    return {'resource':name,'action':action,'count':len(plan['identities']),'digest':bulk_plan_digest(service,name,action,identities,data)}

def bulk_require_completed(result,identities):
    rows=bulk_identities(identities)
    if not isinstance(result,dict) or type(result.get('completed')) is not int or result['completed']!=len(rows):raise RuntimeError('Incomplete bulk action')
    return result
