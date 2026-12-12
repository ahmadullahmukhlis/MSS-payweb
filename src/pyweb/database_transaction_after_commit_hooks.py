from contextlib import contextmanager
class AfterCommit:
    def __init__(self,db,*,max_callbacks=100):
        if type(max_callbacks) is not int or not 1<=max_callbacks<=1000:raise ValueError("Invalid callback budget")
        self.db,self.max_callbacks=db,max_callbacks
    @contextmanager
    def transaction(self):
        callbacks=[]
        active=True
        def defer(callback):
            if not active:raise RuntimeError("Transaction closed")
            if not callable(callback) or len(callbacks)>=self.max_callbacks:raise ValueError("Invalid callback")
            callbacks.append(callback)
        try:
            with self.db.transaction() as session:yield session,defer
        finally:active=False
        failures=[]
        for callback in callbacks:
            try:callback()
            except Exception as error:failures.append(error)
        if failures:raise ExceptionGroup("Transaction committed; callback failure",failures)
