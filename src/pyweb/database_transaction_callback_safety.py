from sqlalchemy import text

def verify_rollback(db,operation=None):
    from .orm_tools import sync_call
    if operation is not None and not callable(operation):raise TypeError("Expected rollback probe callback")
    with db.engine.connect() as conn:
        tx=conn.begin()
        try:
            if operation is None:conn.execute(text("SELECT 1"))
            else:sync_call(operation,conn)
            if not tx.is_active:raise RuntimeError("Probe ended its transaction")
        finally:
            if tx.is_active:tx.rollback()
        if conn.in_transaction():raise RuntimeError("Transaction remains active")
    return True

def transaction_probe(db,callback):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with db.engine.connect() as c:
        tx=c.begin()
        try:
            value=sync_call(callback,c)
            if not tx.is_active or c.get_transaction() is not tx: raise RuntimeError("Callback ended transaction")
            return value
        finally:
            if tx.is_active: tx.rollback()

def transaction_probe_scalar(db,statement,parameters=None):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select): raise TypeError("Expected SELECT")
    return transaction_probe(db,lambda c:c.execute(statement,parameters or {}).scalar_one())

def transaction_probe_rows(db,statement,parameters=None,*,maximum=1000):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid query budget")
    def read(c):
        result=c.execute(statement,parameters or {}).mappings()
        try:
            rows=result.fetchmany(maximum+1)
            if len(rows)>maximum: raise ValueError("Probe row budget exceeded")
            return tuple(dict(row) for row in rows)
        finally: result.close()
    return transaction_probe(db,read)

def transaction_probe_batch(db,callbacks,*,maximum=100):
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(callbacks,(tuple,list)) or not 1<=len(callbacks)<=maximum or any(not callable(v) for v in callbacks): raise ValueError("Invalid callbacks")
    callbacks=tuple(callbacks)
    def run(c):
        tx=c.get_transaction();rows=[]
        for cb in callbacks:
            rows.append(sync_call(cb,c))
            if not tx.is_active or c.get_transaction() is not tx: raise RuntimeError("Callback ended transaction")
        return tuple(rows)
    return transaction_probe(db,run)

def transaction_probe_assert(db,callback,predicate):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError("Expected predicate")
    value=transaction_probe(db,callback)
    if sync_call(predicate,value) is not True: raise AssertionError("Probe failed")
    return value

def transaction_probe_expected_error(db,callback,error_type):
    if not isinstance(error_type,type) or not issubclass(error_type,Exception): raise TypeError("Expected exception type")
    try: transaction_probe(db,callback)
    except error_type: return True
    raise AssertionError("Expected callback error")

def transaction_probe_roundtrip(db,write,read):
    return transaction_probe_batch(db,[write,read])[-1]

def transaction_probe_rollback_report(db,write,read):
    before=transaction_probe(db,read);during=transaction_probe_roundtrip(db,write,read);after=transaction_probe(db,read)
    return {"before":before,"during":during,"after":after,"restored":before==after}

def transaction_probe_require_rollback(db,write,read):
    report=transaction_probe_rollback_report(db,write,read)
    if not report["restored"]: raise RuntimeError("Rollback probe failed")
    return report

def transaction_probe_authorized(db,callback,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor) is not True: raise PermissionError("Probe denied")
    return transaction_probe(db,callback)
