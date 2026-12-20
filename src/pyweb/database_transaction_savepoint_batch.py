from sqlalchemy.exc import IntegrityError

def process_batch(session,items,handler,*,limit=100):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    prepared=[]
    for item in items:
        if len(prepared)>=limit:raise ValueError("Batch exceeds limit")
        prepared.append(item)
    session.flush()
    results=[]
    for index,item in enumerate(prepared):
        try:
            with session.begin_nested():
                handler(session,item)
                session.flush()
        except IntegrityError:results.append({"index":index,"accepted":False})
        else:results.append({"index":index,"accepted":True})
    return results

def validate_results(results):
    if not isinstance(results,(tuple,list)) or len(results)>1000 or any(not isinstance(r,dict) or type(r.get("index")) is not int or r["index"]!=i or type(r.get("accepted")) is not bool for i,r in enumerate(results)):raise ValueError("Invalid batch results")
    return results

def accepted_indices(results):
    return tuple(r["index"] for r in validate_results(results) if r["accepted"])

def rejected_indices(results):
    return tuple(r["index"] for r in validate_results(results) if not r["accepted"])

def batch_summary(results):
    return {"total":len(validate_results(results)),"accepted":len(accepted_indices(results)),"rejected":len(rejected_indices(results))}

def accepted_items(items,results):
    if not isinstance(items,(list,tuple)) or len(items)!=len(validate_results(results)):raise ValueError("Batch mismatch")
    return tuple(items[i] for i in accepted_indices(results))

def rejected_items(items,results):
    if not isinstance(items,(list,tuple)) or len(items)!=len(validate_results(results)):raise ValueError("Batch mismatch")
    return tuple(items[i] for i in rejected_indices(results))

def require_all_accepted(results):
    if rejected_indices(results):raise RuntimeError("Batch contains rejected items")
    return results

def process_batch_report(session,items,handler,*,limit=100):
    results=process_batch(session,items,handler,limit=limit)
    return {"results":results,"summary":batch_summary(results)}

def process_strict_batch(session,items,handler,*,limit=100):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if not callable(handler):raise TypeError("Handler required")
    session.flush()
    with session.begin_nested():
        return require_all_accepted(process_batch(session,items,handler,limit=limit))

def retry_rejected_batch(session,items,results,handler,*,limit=100):
    selected=rejected_items(items,results)
    retried=process_batch(session,selected,handler,limit=limit)
    original=rejected_indices(results)
    return [{"index":original[r["index"]],"accepted":r["accepted"]} for r in validate_results(retried)]
