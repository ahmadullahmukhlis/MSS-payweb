from sqlalchemy import inspect,select,delete

def cleanup(session,model,predicate,*,limit=100,confirm=False):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    keys=inspect(model).primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    key=keys[0]
    ids=list(session.scalars(select(key).where(predicate).order_by(key).limit(limit)))
    if confirm is not True or not ids:return {"selected":len(ids),"deleted":0}
    return {"selected":len(ids),"deleted":session.execute(delete(model).where(key.in_(ids),predicate)).rowcount}

def validate_cleanup_limit(limit):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid cleanup limit")
    return limit

def preview_cleanup(session,model,predicate,*,limit=100):
    return cleanup(session,model,predicate,limit=validate_cleanup_limit(limit),confirm=False)

def validate_cleanup_result(result):
    if not isinstance(result,dict) or type(result.get("selected")) is not int or type(result.get("deleted")) is not int or not 0<=result["deleted"]<=result["selected"]:raise ValueError("Invalid cleanup result")
    return result

def remaining_selected(result):
    result=validate_cleanup_result(result)
    return result["selected"]-result["deleted"]

def cleanup_complete(result):
    return remaining_selected(result)==0

def execute_cleanup(session,model,predicate,*,limit=100,confirmed=False):
    if confirmed is not True:raise PermissionError("Explicit cleanup confirmation required")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    return validate_cleanup_result(cleanup(session,model,predicate,limit=validate_cleanup_limit(limit),confirm=True))

def cleanup_summary(results):
    results=tuple(validate_cleanup_result(r) for r in results)
    return {"batches":len(results),"selected":sum(r["selected"] for r in results),"deleted":sum(r["deleted"] for r in results),"remaining_selected":sum(remaining_selected(r) for r in results)}

def cleanup_batches(session,model,predicate,*,limit=100,max_batches=10,confirmed=False):
    validate_cleanup_limit(limit)
    if type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError("Invalid batch budget")
    if confirmed is not True:raise PermissionError("Explicit cleanup confirmation required")
    results=[]
    for _ in range(max_batches):
        result=execute_cleanup(session,model,predicate,limit=limit,confirmed=True)
        results.append(result)
        if result["selected"]<limit or result["deleted"]==0 or not cleanup_complete(result):break
    return tuple(results)

def cleanup_report(session,model,predicate,*,limit=100,max_batches=10,confirmed=False):
    results=cleanup_batches(session,model,predicate,limit=limit,max_batches=max_batches,confirmed=confirmed)
    return {"results":results,"summary":cleanup_summary(results)}

def require_cleanup_complete(result):
    if not cleanup_complete(result):raise RuntimeError("Selected rows were not all deleted")
    return result

