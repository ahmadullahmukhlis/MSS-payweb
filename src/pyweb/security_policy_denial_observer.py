from fastapi import Depends,HTTPException

def audited_authorization(auth,policy,record,*,action,isolate_observer=False):
    if not isinstance(action,str) or not 1<=len(action)<=200 or not action.strip() or any(ord(c)<32 or ord(c)==127 for c in action) or not callable(policy) or not callable(record) or type(isolate_observer) is not bool:raise ValueError("Invalid audit configuration")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            allowed=policy(s,user) is True
        if not allowed:
            try:record({"user_id":user["id"],"action":action,"result":"denied"})
            except Exception:
                if not isolate_observer:raise
            raise HTTPException(403,"Access denied")
        return user
    return dependency


def denial_event(user_id,action):
    if type(user_id) is not int or user_id<1 or not isinstance(action,str) or not 1<=len(action)<=200 or not action.strip() or any(ord(c)<32 or ord(c)==127 for c in action):raise ValueError('Invalid denial event')
    return {'user_id':user_id,'action':action,'result':'denied'}


def denial_event_validate(row):
    if not isinstance(row,dict) or set(row)!={'user_id','action','result'} or row['result']!='denied':raise ValueError('Invalid denial event')
    return denial_event(row['user_id'],row['action'])


def denial_event_record(record,user_id,action,*,isolate=False):
    from .orm_tools import sync_call
    if not callable(record) or type(isolate) is not bool:raise ValueError('Invalid recorder')
    event=denial_event(user_id,action)
    try:sync_call(record,event)
    except Exception:
        if not isolate:raise
        return False
    return True


def denial_inventory(events,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid audit budget')
    rows=tuple(islice(events,maximum+1))
    if len(rows)>maximum:raise ValueError('Audit budget exceeded')
    return tuple(denial_event_validate(v) for v in rows)


def denial_action_counts(events):
    from collections import Counter
    return dict(Counter(v['action'] for v in denial_inventory(events)))


def denial_user_counts(events):
    from collections import Counter
    return dict(Counter(v['user_id'] for v in denial_inventory(events)))


def denial_public_report(events):
    rows=denial_inventory(events)
    return {'count':len(rows),'actions':denial_action_counts(rows),'distinct_users':len(denial_user_counts(rows))}


def denial_record_chain(*recorders,*,isolate=False):
    from .orm_tools import sync_call
    if not 1<=len(recorders)<=16 or any(not callable(v) for v in recorders) or type(isolate) is not bool:raise ValueError('Invalid recorders')
    def record(event):
        row=denial_event_validate(event);failures=[]
        for callback in recorders:
            try:sync_call(callback,dict(row))
            except Exception as error:failures.append(error)
        if failures and not isolate:raise ExceptionGroup('Denial audit failed',failures)
        return not failures
    return record


def denial_filter_actions(record,actions):
    from .orm_tools import sync_call
    if not callable(record) or not isinstance(actions,(list,tuple)) or len(actions)>1000 or any(not isinstance(k,str) for k in actions):raise ValueError('Invalid action filter')
    allowed=frozenset(actions)
    def filtered(event):
        row=denial_event_validate(event)
        if row['action'] in allowed:return sync_call(record,row)
    return filtered


def audited_policy_dependency(auth,policy,record,*,action,isolate_observer=False):
    from .orm_tools import sync_call
    if not callable(policy) or not callable(record) or type(isolate_observer) is not bool:raise ValueError('Invalid audit policy')
    denial_event(1,action)
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as session:allowed=sync_call(policy,session,user) is True
        if not allowed:
            denial_event_record(record,user['id'],action,isolate=isolate_observer)
            raise HTTPException(403,'Access denied',headers={'Cache-Control':'no-store'})
        return user
    return dependency
