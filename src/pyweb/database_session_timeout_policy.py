from sqlalchemy import text

def set_statement_timeout(session,milliseconds):
    if type(milliseconds) is not int or not 1<=milliseconds<=3600000:raise ValueError("Invalid timeout")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    session.execute(text("SELECT set_config('statement_timeout', :duration, true)"),{"duration":str(milliseconds)+"ms"})

def validate_timeout(milliseconds):
    if type(milliseconds) is not int or not 1<=milliseconds<=3600000: raise ValueError('Invalid timeout')
    return milliseconds

def timeout_from_seconds(seconds):
    from decimal import Decimal,InvalidOperation
    if isinstance(seconds,bool) or not isinstance(seconds,(int,float,str,Decimal)): raise ValueError('Invalid seconds')
    try: value=Decimal(str(seconds))*1000
    except InvalidOperation: raise ValueError('Invalid seconds') from None
    if not value.is_finite() or not 1<=value<=3600000 or value!=value.to_integral_value(): raise ValueError('Invalid seconds')
    return validate_timeout(int(value))

def timeout_supported(session):
    return session.get_bind().dialect.name=='postgresql'

def require_timeout_session(session):
    if not session.in_transaction(): raise RuntimeError('Active transaction required')
    if not timeout_supported(session): raise NotImplementedError('PostgreSQL required')
    return session

def set_lock_timeout(session,milliseconds):
    value=validate_timeout(milliseconds);require_timeout_session(session)
    session.execute(text("SELECT set_config('lock_timeout', :duration, true)"),{'duration':f'{value}ms'})

def set_idle_transaction_timeout(session,milliseconds):
    value=validate_timeout(milliseconds);require_timeout_session(session)
    session.execute(text("SELECT set_config('idle_in_transaction_session_timeout', :duration, true)"),{'duration':f'{value}ms'})

def read_statement_timeout(session):
    require_timeout_session(session)
    return session.execute(text("SELECT current_setting('statement_timeout')")).scalar_one()

def read_lock_timeout(session):
    require_timeout_session(session)
    return session.execute(text("SELECT current_setting('lock_timeout')")).scalar_one()

def apply_timeout_policy(session,*,statement=None,lock=None,idle=None):
    values={'statement':statement,'lock':lock,'idle':idle}
    prepared={k:validate_timeout(v) for k,v in values.items() if v is not None}
    require_timeout_session(session)
    for key,fn in [('statement',set_statement_timeout),('lock',set_lock_timeout),('idle',set_idle_transaction_timeout)]:
        if key in prepared: fn(session,prepared[key])
    return prepared

def timeout_policy_report(session):
    require_timeout_session(session)
    return {'statement':read_statement_timeout(session),'lock':read_lock_timeout(session),'idle':session.execute(text("SELECT current_setting('idle_in_transaction_session_timeout')")).scalar_one()}

def parse_timeout_milliseconds(value):
    import re
    if not isinstance(value,str) or not (match:=re.fullmatch(r'([0-9]{1,12})(ms|s|min|h|d)?',value)): raise ValueError('Invalid timeout setting')
    return int(match[1])*{'ms':1,'s':1000,'min':60000,'h':3600000,'d':86400000,None:1}[match[2]]

def timeout_setting_name(name):
    names={'statement':'statement_timeout','lock':'lock_timeout','idle':'idle_in_transaction_session_timeout'}
    if not isinstance(name,str) or name not in names: raise ValueError('Unknown timeout')
    return names[name]

def timeout_current(session,name):
    require_timeout_session(session);key=timeout_setting_name(name)
    return parse_timeout_milliseconds(session.execute(text(f"SELECT current_setting('{key}')")).scalar_one())

def timeout_set_local(session,name,milliseconds):
    key=timeout_setting_name(name)
    if type(milliseconds) is not int or not 0<=milliseconds<=3600000: raise ValueError('Invalid timeout')
    require_timeout_session(session);session.execute(text(f"SELECT set_config('{key}', :duration, true)"),{'duration':f'{milliseconds}ms'})
    return milliseconds

def timeout_snapshot(session):
    return {k:timeout_current(session,k) for k in ('statement','lock','idle')}

def timeout_validate_document(document):
    if not isinstance(document,dict) or not document.keys()<={'statement','lock','idle'} or any(type(v) is not int or not 0<=v<=3600000 for v in document.values()): raise ValueError('Invalid timeout document')
    return dict(document)

def timeout_apply_document(session,document):
    rows=timeout_validate_document(document);require_timeout_session(session)
    for k,v in rows.items(): timeout_set_local(session,k,v)
    return rows

def timeout_require_policy(session,document):
    rows=timeout_validate_document(document);actual=timeout_snapshot(session)
    if any(actual[k]!=v for k,v in rows.items()): raise RuntimeError('Timeout policy mismatch')
    return actual

def timeout_policy_delta(before,after):
    a,b=map(timeout_validate_document,(before,after))
    return {k:(a.get(k),b.get(k)) for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}

def timeout_restrict(session,document):
    rows=timeout_validate_document(document);current=timeout_snapshot(session)
    if any(current[k]!=0 and (v==0 or v>current[k]) for k,v in rows.items()): raise ValueError('Timeout expansion denied')
    return timeout_apply_document(session,rows)
