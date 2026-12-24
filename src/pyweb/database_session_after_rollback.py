from sqlalchemy import event

def after_rollback(session,callback):
    if not session.in_transaction() or session.in_nested_transaction():raise RuntimeError("Outer transaction required")
    if not callable(callback):raise TypeError("Callback required")
    state={"rolled_back":False,"done":False}
    def mark(s):
        if not s.in_nested_transaction():state["rolled_back"]=True
    def finish(s,transaction):
        if transaction.parent is None and not state["done"]:
            state["done"]=True
            if state["rolled_back"]:callback()
    event.listen(session,"after_rollback",mark)
    event.listen(session,"after_transaction_end",finish)

def rollback_callback_inventory(callbacks):
    from itertools import islice
    rows=tuple(islice(callbacks,101))
    if not 1<=len(rows)<=100 or any(not callable(v) for v in rows): raise ValueError('Invalid callbacks')
    return rows

def rollback_root_transaction(session):
    if not session.in_transaction() or session.in_nested_transaction() or session.get_transaction() is None: raise RuntimeError('Root transaction required')
    return session.get_transaction()

def rollback_callback_outcomes(callbacks):
    from .orm_tools import sync_call
    rows=[]
    for i,fn in enumerate(rollback_callback_inventory(callbacks)):
        try: sync_call(fn)
        except Exception as exc: rows.append({'index':i,'ok':False,'error_type':type(exc).__name__})
        else: rows.append({'index':i,'ok':True})
    return tuple(rows)

def managed_rollback_callbacks(session,callbacks):
    from contextlib import contextmanager
    rows=rollback_callback_inventory(callbacks)
    @contextmanager
    def scope():
        root=rollback_root_transaction(session);report={'rolled_back':False,'ended':False,'outcomes':()}
        def mark(s):
            if not s.in_nested_transaction() and s.get_transaction() is root: report['rolled_back']=True
        def finish(s,transaction):
            if transaction is root and not report['ended']:
                report['ended']=True
                if report['rolled_back']: report['outcomes']=rollback_callback_outcomes(rows)
        event.listen(session,'after_rollback',mark);event.listen(session,'after_transaction_end',finish)
        try: yield report
        finally:
            event.remove(session,'after_rollback',mark);event.remove(session,'after_transaction_end',finish)
    return scope()

def rollback_report(report):
    if not isinstance(report,dict) or set(report)!={'rolled_back','ended','outcomes'} or any(type(report[k]) is not bool for k in ('rolled_back','ended')) or not isinstance(report['outcomes'],(tuple,list)): raise ValueError('Invalid rollback report')
    rows=report['outcomes']
    if len(rows)>100 or any(not isinstance(v,dict) or v.get('index')!=i or type(v.get('ok')) is not bool for i,v in enumerate(rows)): raise ValueError('Invalid callback results')
    return {'rolled_back':report['rolled_back'],'ended':report['ended'],'callbacks':len(rows),'failed':tuple(v['index'] for v in rows if not v['ok'])}

def rollback_require_callbacks(report):
    row=rollback_report(report)
    if not row['ended'] or not row['rolled_back'] or row['failed']: raise RuntimeError('Rollback callbacks incomplete')
    return row

def rollback_callback_failure_indices(report):
    return rollback_report(report)['failed']

def rollback_retry_failed(callbacks,report,*,confirmed=False):
    if confirmed is not True: raise PermissionError('Retry not confirmed')
    rows=rollback_callback_inventory(callbacks);failed=rollback_callback_failure_indices(report)
    if any(i>=len(rows) for i in failed): raise ValueError('Callback inventory mismatch')
    return tuple({'index':i,**{k:v for k,v in rollback_callback_outcomes([rows[i]])[0].items() if k!='index'}} for i in failed)

def rollback_observed_transaction(session,operation,callbacks):
    from .orm_tools import sync_call
    if not callable(operation): raise TypeError('Expected operation')
    if session.in_transaction(): raise RuntimeError('Idle session required')
    rows=rollback_callback_inventory(callbacks)
    transaction=session.begin()
    with managed_rollback_callbacks(session,rows) as report:
        with transaction:
            result=sync_call(operation,session)
    return {'result':result,'report':rollback_report(report)}

def rollback_registered_callback(session,callback):
    return managed_rollback_callbacks(session,[callback])


class RollbackObservation:
    """Own a root transaction and keep its report even when an operation fails."""
    def __init__(self,session,callbacks):
        self.session=session
        self.callbacks=rollback_callback_inventory(callbacks)
        self.report=None
        self._running=False

    @property
    def completed(self):
        return self.report is not None and self.report["ended"]

    def summary(self):
        if self.report is None:raise RuntimeError("Transaction not started")
        return rollback_report(self.report)

    def run(self,operation):
        from .orm_tools import sync_call
        if not callable(operation):raise TypeError("Expected operation")
        if self._running or self.report is not None or self.session.in_transaction():
            raise RuntimeError("Unused observer and idle session required")
        self._running=True
        try:
            transaction=self.session.begin()
            with managed_rollback_callbacks(self.session,self.callbacks) as report:
                self.report=report
                with transaction:
                    result=sync_call(operation,self.session)
            return result
        finally:
            self._running=False

    def require_rollback(self):
        if self.report is None:raise RuntimeError("Transaction not started")
        return rollback_require_callbacks(self.report)

    def retry_failed(self,*,confirmed=False):
        if not self.completed or not self.report["rolled_back"]:
            raise RuntimeError("Completed rollback required")
        return rollback_retry_failed(self.callbacks,self.report,confirmed=confirmed)
