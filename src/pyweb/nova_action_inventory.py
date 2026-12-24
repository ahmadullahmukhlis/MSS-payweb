"""Expose only registered actions that current record policies permit."""
from fastapi import HTTPException
from .nova_actions import RecordActions
from .orm_tools import sync_call

def available_actions(service,user,name,identity):
    if not isinstance(service,RecordActions):raise TypeError("Record actions required")
    if user is None:raise HTTPException(403,"Action inventory denied")
    with service.resources.db.transaction() as s:
        resource,row=service._record(s,user,name,identity,"view")
        result=[]
        for (resource_name,action),definition in sorted(service.actions.items()):
            if resource_name!=name:continue
            if sync_call(resource.authorize,user,"action:"+action) is True and sync_call(definition.authorize,user,row) is True:
                result.append(action)
    return {"id":identity,"actions":result}
