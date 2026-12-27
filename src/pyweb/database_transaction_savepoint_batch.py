from sqlalchemy.exc import IntegrityError
from .orm_tools import savepoint,sync_call

def process_batch(session,items,handler,*,limit=100):
    if not callable(handler):raise TypeError('Expected handler')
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
            with savepoint(session):
                sync_call(handler,session,item)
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
    with savepoint(session):
        return require_all_accepted(process_batch(session,items,handler,limit=limit))

def retry_rejected_batch(session,items,results,handler,*,limit=100):
    selected=rejected_items(items,results)
    retried=process_batch(session,selected,handler,limit=limit)
    original=rejected_indices(results)
    return [{"index":original[r["index"]],"accepted":r["accepted"]} for r in validate_results(retried)]

def merge_batch_retry(previous,retried):
    rows=[dict(v) for v in validate_results(previous)]
    if not isinstance(retried,(list,tuple)) or len(retried)>len(rows): raise ValueError("Invalid retry results")
    seen=set()
    for row in retried:
        if not isinstance(row,dict) or set(row)!={"index","accepted"} or type(row["index"]) is not int or not 0<=row["index"]<len(rows) or type(row["accepted"]) is not bool or row["index"] in seen or rows[row["index"]]["accepted"]: raise ValueError("Invalid retry result")
        seen.add(row["index"]);rows[row["index"]]=dict(row)
    return rows

def batch_retry_report(previous,retried):
    rows=merge_batch_retry(previous,retried)
    return {"results":rows,"summary":batch_summary(rows)}

def batch_acceptance_ratio(results):
    rows=validate_results(results)
    return len(accepted_indices(rows))/len(rows) if rows else None

def batch_require_ratio(results,minimum):
    import math
    if type(minimum) not in (int,float) or not math.isfinite(minimum) or not 0<=minimum<=1: raise ValueError("Invalid ratio")
    ratio=batch_acceptance_ratio(results)
    if ratio is None or ratio<minimum: raise RuntimeError("Acceptance below target")
    return results

def batch_rejected_plan(items,results):
    values=rejected_items(items,results)
    return tuple(zip(rejected_indices(results),values))

def batch_selected(items,indices):
    if not isinstance(items,(list,tuple)) or len(items)>1000 or not isinstance(indices,(list,tuple)) or len(indices)>1000 or len(set(indices))!=len(indices) or any(type(i) is not int or not 0<=i<len(items) for i in indices): raise ValueError("Invalid selection")
    return tuple(items[i] for i in indices)

def process_selected_batch(session,items,indices,handler,*,limit=100):
    selected=batch_selected(items,indices)
    if not callable(handler): raise TypeError("Expected handler")
    rows=process_batch(session,selected,handler,limit=limit)
    return [{"index":indices[r["index"]],"accepted":r["accepted"]} for r in rows]

def retry_authorized_batch(session,items,results,handler,*,actor,authorize,limit=100):
    from .orm_tools import sync_call
    from copy import deepcopy
    plan=deepcopy(batch_rejected_plan(items,results))
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,i,deepcopy(item)) is not True for i,item in plan): raise PermissionError("Retry denied")
    rows=process_batch(session,[item for _,item in plan],handler,limit=limit)
    return [{"index":plan[row["index"]][0],"accepted":row["accepted"]} for row in validate_results(rows)]

def process_ratio_batch(session,items,handler,minimum,*,limit=100):
    if not session.in_transaction(): raise RuntimeError("Active transaction required")
    if not callable(handler): raise TypeError("Expected handler")
    session.flush()
    with savepoint(session): return batch_require_ratio(process_batch(session,items,handler,limit=limit),minimum)

def batch_result_documents(results):
    return tuple({"index":r["index"],"accepted":r["accepted"]} for r in validate_results(results))

def batch_validate_rejection_budget(maximum):
    if type(maximum) is not int or not 0<=maximum<=1000: raise ValueError('Invalid rejection budget')
    return maximum

def batch_rejection_budget_report(results,maximum):
    batch_validate_rejection_budget(maximum);summary=batch_summary(results)
    return {**summary,'maximum_rejections':maximum,'within_budget':summary['rejected']<=maximum,'remaining':max(0,maximum-summary['rejected'])}

def batch_require_rejection_budget(results,maximum):
    if not batch_rejection_budget_report(results,maximum)['within_budget']: raise RuntimeError('Rejection budget exceeded')
    return results

def process_budgeted_batch(session,items,handler,*,maximum_rejections,limit=100):
    from .orm_tools import sync_call
    batch_validate_rejection_budget(maximum_rejections)
    if not session.in_transaction() or not callable(handler): raise ValueError('Active transaction and handler required')
    session.flush()
    with savepoint(session): return batch_require_rejection_budget(process_batch(session,items,lambda s,v:sync_call(handler,s,v),limit=limit),maximum_rejections)

def batch_result_transition(previous,current):
    a,b=map(validate_results,(previous,current))
    if len(a)!=len(b) or any(v['accepted'] and not w['accepted'] for v,w in zip(a,b)): raise ValueError('Invalid result transition')
    return {'recovered':tuple(v['index'] for v,w in zip(a,b) if not v['accepted'] and w['accepted']),'remaining':rejected_indices(b)}

def batch_retry_budget(items,results,*,maximum):
    batch_validate_rejection_budget(maximum);plan=batch_rejected_plan(items,results)
    if len(plan)>maximum: raise ValueError('Retry budget exceeded')
    return plan

def batch_retry_budgeted(session,items,results,handler,*,maximum,limit=100):
    batch_retry_budget(items,results,maximum=maximum)
    return batch_retry_report(results,retry_rejected_batch(session,items,results,handler,limit=limit))

def batch_result_digest(results):
    import hashlib,json
    return hashlib.sha256(json.dumps(batch_result_documents(results),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def batch_require_digest(results,expected):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or not hmac.compare_digest(batch_result_digest(results),expected): raise ValueError('Result mismatch')
    return batch_result_documents(results)

def batch_retry_report_checked(previous,retried):
    report=batch_retry_report(previous,retried)
    return {**report,'transition':batch_result_transition(previous,report['results']),'digest':batch_result_digest(report['results'])}
