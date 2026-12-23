class ResponseBytes:
    def __init__(self,app,*,record):
        if not callable(record):raise TypeError("Recorder required")
        self.app,self.record=app,record
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        total=0
        completed=False
        async def wrapped(message):
            nonlocal total,completed
            await send(message)
            if message["type"]=="http.response.body":
                total+=len(message.get("body",b""))
                completed=not message.get("more_body",False)
        try:await self.app(scope,receive,wrapped)
        finally:
            try:self.record({"route":getattr(scope.get("route"),"path_format","unmatched"),"bytes":total,"completed":completed})
            except Exception:pass

def content_length(headers):
    values=[v for k,v in headers if k.lower()==b'content-length']
    if not values: return None
    if len(values)!=1 or not values[0].isdigit() or len(values[0])>19: raise ValueError('Invalid Content-Length')
    return int(values[0])

def transfer_initial(scope):
    return {'method':scope.get('method','GET'),'status':None,'bytes':0,'declared':None,'completed':False,'invalid_length':False}

def transfer_start(state,message):
    if state['status'] is not None: raise ValueError('Duplicate response start')
    state['status']=message['status']
    try: state['declared']=content_length(message.get('headers',()))
    except ValueError: state['invalid_length']=True
    return state

def transfer_body(state,message):
    if state['completed']: raise ValueError('Response already complete')
    state['bytes']+=len(message.get('body',b'')); state['completed']=not message.get('more_body',False)
    return state

def transfer_bodyless(state):
    status=state['status']
    return state['method']=='HEAD' or status is not None and (100<=status<200 or status in (204,304))

def transfer_mismatch(state):
    if state['invalid_length']: return True
    if not state['completed']: return False
    if transfer_bodyless(state): return state['bytes']!=0
    return state['declared'] is not None and state['declared']!=state['bytes']

def transfer_report(scope,state,*,maximum=None):
    if maximum is not None and (type(maximum) is not int or maximum<0): raise ValueError('Invalid response budget')
    return {**state,'route':getattr(scope.get('route'),'path_format','unmatched'),'length_mismatch':transfer_mismatch(state),'over_budget':maximum is not None and state['bytes']>maximum}

def route_transfer_budget(scope,budgets,default=None):
    route=getattr(scope.get('route'),'path_format','unmatched'); maximum=budgets.get(route,default)
    if maximum is not None and (type(maximum) is not int or maximum<0): raise ValueError('Invalid route budget')
    return maximum

def transfer_metrics(app,*,record,budgets=None,default=None):
    if not callable(record): raise TypeError('Recorder required')
    budgets=dict(budgets or {})
    for v in (*budgets.values(),default):
        if v is not None and (type(v) is not int or v<0): raise ValueError('Invalid budget')
    async def middleware(scope,receive,send):
        if scope['type']!='http': return await app(scope,receive,send)
        state=transfer_initial(scope)
        async def wrapped(message):
            await send(message)
            if message['type']=='http.response.start': transfer_start(state,message)
            elif message['type']=='http.response.body': transfer_body(state,message)
        try: await app(scope,receive,wrapped)
        finally:
            try: record(transfer_report(scope,state,maximum=route_transfer_budget(scope,budgets,default)))
            except Exception: pass
    return middleware

def summarize_transfers(records,*,limit=10000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100000: raise ValueError('Invalid report limit')
    rows=list(islice(records,limit+1))
    if len(rows)>limit: raise ValueError('Report budget exceeded')
    return {'responses':len(rows),'bytes':sum(r['bytes'] for r in rows),'completed':sum(r['completed'] for r in rows),'mismatches':sum(r['length_mismatch'] for r in rows),'over_budget':sum(r['over_budget'] for r in rows)}
