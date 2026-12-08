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
