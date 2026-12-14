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
