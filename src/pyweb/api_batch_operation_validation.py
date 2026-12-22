from dataclasses import dataclass
import re
from collections.abc import Mapping
from copy import deepcopy

@dataclass(frozen=True)
class BatchOperation:
    operation_id:str
    action:str
    data:dict

def validate_batch(operations, allowed_actions, *, maximum=50):
    if not isinstance(operations,(list,tuple)) or type(maximum) is not int or not 1<=maximum<=1000 or len(operations)>maximum:
        raise ValueError("Invalid batch size")
    result=[]
    seen=set()
    for row in operations:
        if not isinstance(row,Mapping) or set(row)!={"id","action","data"}:
            raise ValueError("Invalid operation shape")
        key,action,data=row["id"],row["action"],row["data"]
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",key) or key in seen:
            raise ValueError("Invalid operation identifier")
        if not isinstance(action,str) or action not in allowed_actions or not isinstance(data,dict):
            raise ValueError("Invalid operation")
        seen.add(key)
        result.append(BatchOperation(key,action,deepcopy(data)))
    return tuple(result)

def operation_document(operation):
    if not isinstance(operation,BatchOperation): raise TypeError("Expected operation")
    return {"id":operation.operation_id,"action":operation.action,"data":deepcopy(operation.data)}

def operation_index(operations,allowed_actions,*,maximum=50):
    return {op.operation_id:op for op in validate_batch(operations,allowed_actions,maximum=maximum)}

def operation_groups(operations,allowed_actions,*,maximum=50):
    result={}
    for op in validate_batch(operations,allowed_actions,maximum=maximum): result.setdefault(op.action,[]).append(op)
    return {key:tuple(rows) for key,rows in result.items()}

def operation_counts(operations,allowed_actions,*,maximum=50):
    return {k:len(v) for k,v in operation_groups(operations,allowed_actions,maximum=maximum).items()}

def operation_select(operations,allowed_actions,identifiers,*,maximum=50):
    if not isinstance(identifiers,(list,tuple)) or len(identifiers)>maximum: raise ValueError("Invalid operation selection")
    index=operation_index(operations,allowed_actions,maximum=maximum)
    return tuple(index[k] for k in dict.fromkeys(identifiers))

def operation_validate_data(operations,validators,*,maximum=50):
    from .orm_tools import sync_call
    if not isinstance(validators,Mapping) or any(not callable(v) for v in validators.values()): raise ValueError("Invalid validators")
    rows=validate_batch(operations,validators,maximum=maximum)
    result=[]
    for row in rows:
        value=sync_call(validators[row.action],deepcopy(row.data))
        if not isinstance(value,dict): raise ValueError("Expected validated mapping")
        result.append(BatchOperation(row.operation_id,row.action,deepcopy(value)))
    return tuple(result)

def operation_authorize(operations,handlers,actor,authorize,*,maximum=50):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or not isinstance(handlers,Mapping) or any(not callable(v) for v in handlers.values()): raise ValueError("Invalid execution policy")
    rows=validate_batch(operations,handlers,maximum=maximum)
    if any(sync_call(authorize,actor,row.action,deepcopy(row.data)) is not True for row in rows): raise PermissionError("Batch denied")
    return rows

def operation_execute(operations,handlers,actor,authorize,*,maximum=50):
    from .orm_tools import sync_call
    rows=operation_authorize(operations,handlers,actor,authorize,maximum=maximum)
    return tuple({"id":row.operation_id,"result":sync_call(handlers[row.action],actor,deepcopy(row.data))} for row in rows)

def operation_execute_transaction(db,operations,handlers,actor,authorize,*,maximum=50):
    from .orm_tools import sync_call
    rows=operation_authorize(operations,handlers,actor,authorize,maximum=maximum)
    with db.transaction() as session:
        return tuple({"id":row.operation_id,"result":sync_call(handlers[row.action],session,actor,deepcopy(row.data))} for row in rows)

def operation_plan(operations,allowed_actions,*,maximum=50):
    rows=validate_batch(operations,allowed_actions,maximum=maximum)
    return {"count":len(rows),"ids":tuple(r.operation_id for r in rows),"actions":tuple(dict.fromkeys(r.action for r in rows))}

def batch_contract(handlers,validators,limits):
    if not isinstance(handlers,Mapping) or not 1<=len(handlers)<=100 or not isinstance(validators,Mapping) or not isinstance(limits,Mapping) or handlers.keys()!=validators.keys() or handlers.keys()!=limits.keys() or any(not callable(v) for v in (*handlers.values(),*validators.values())) or any(type(v) is not int or not 1<=v<=1000 for v in limits.values()):raise ValueError("Invalid batch contract")
    return {"handlers":dict(handlers),"validators":dict(validators),"limits":dict(limits)}

def batch_contract_prepare(operations,contract,*,maximum=50):
    contract=batch_contract(**contract)
    rows=operation_validate_data(operations,contract["validators"],maximum=maximum)
    from collections import Counter
    if any(n>contract["limits"][action] for action,n in Counter(r.action for r in rows).items()):raise ValueError("Action limit exceeded")
    return tuple(operation_document(r) for r in rows)

def batch_contract_authorize(operations,contract,actor,authorize,*,maximum=50):
    rows=batch_contract_prepare(operations,contract,maximum=maximum)
    operation_authorize(rows,contract["handlers"],actor,authorize,maximum=maximum)
    return rows

def batch_contract_digest(operations,contract,*,maximum=50):
    import json,hashlib
    rows=batch_contract_prepare(operations,contract,maximum=maximum)
    return hashlib.sha256(json.dumps(rows,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()

def batch_contract_preview(operations,contract,actor,authorize,*,maximum=50):
    rows=batch_contract_authorize(operations,contract,actor,authorize,maximum=maximum)
    import json,hashlib
    digest=hashlib.sha256(json.dumps(rows,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
    return {**operation_plan(rows,contract["handlers"],maximum=maximum),"digest":digest}

def batch_contract_execute(db,operations,contract,actor,authorize,*,maximum=50):
    rows=batch_contract_authorize(operations,contract,actor,authorize,maximum=maximum)
    return operation_execute_transaction(db,rows,contract["handlers"],actor,authorize,maximum=maximum)

def batch_contract_confirmed(db,operations,contract,actor,authorize,expected,*,maximum=50):
    import json,hashlib,hmac
    rows=batch_contract_authorize(operations,contract,actor,authorize,maximum=maximum)
    digest=hashlib.sha256(json.dumps(rows,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
    if not isinstance(expected,str) or len(expected)!=64 or not expected.isascii() or not hmac.compare_digest(digest,expected):raise ValueError("Batch plan changed")
    return operation_execute_transaction(db,rows,contract["handlers"],actor,authorize,maximum=maximum)

def batch_contract_response(results):
    from fastapi.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    return JSONResponse({"results":jsonable_encoder(results)},headers={"Cache-Control":"no-store"})

def batch_contract_endpoint(db,contract,authorize,current_user,*,maximum=50):
    from fastapi import Depends,HTTPException
    contract=batch_contract(**contract)
    if not callable(authorize) or not callable(current_user):raise TypeError("Expected policies")
    def endpoint(operations:list[dict],user=Depends(current_user)):
        if user is None:raise HTTPException(401)
        try:result=batch_contract_execute(db,operations,contract,user,authorize,maximum=maximum)
        except PermissionError:raise HTTPException(403,"Batch denied") from None
        except ValueError:raise HTTPException(422,"Invalid batch") from None
        return batch_contract_response(result)
    return endpoint

def batch_contract_install(app,path,db,contract,authorize,current_user,*,maximum=50):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Invalid route")
    if any(getattr(r,"path",None)==path and "POST" in (getattr(r,"methods",None) or ()) for r in app.routes):raise ValueError("Duplicate route")
    handler=batch_contract_endpoint(db,contract,authorize,current_user,maximum=maximum)
    app.add_api_route(path,handler,methods=["POST"])
    return handler
