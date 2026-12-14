from contextlib import contextmanager
class OnRollback:
    def __init__(self,db,*,max_callbacks=100):
        if type(max_callbacks) is not int or not 1<=max_callbacks<=1000:raise ValueError("Invalid callback limit")
        self.db,self.max_callbacks=db,max_callbacks
    @contextmanager
    def transaction(self):
        callbacks=[]
        active=True
        def defer(callback):
            if not active:raise RuntimeError("Transaction closed")
            if not callable(callback) or len(callbacks)>=self.max_callbacks:raise ValueError("Invalid rollback callback")
            callbacks.append(callback)
        try:
            with self.db.transaction() as session:yield session,defer
        except Exception as original:
            active=False
            failures=[]
            for callback in reversed(callbacks):
                try:callback()
                except Exception as error:failures.append(error)
            if failures:raise ExceptionGroup("Transaction and rollback callback failures",[original,*failures]) from original
            raise
        finally:active=False
