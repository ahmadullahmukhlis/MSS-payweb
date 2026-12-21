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
