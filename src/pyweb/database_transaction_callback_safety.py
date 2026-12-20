from sqlalchemy import text

def verify_rollback(db,operation=None):
    if operation is not None and not callable(operation):raise TypeError("Expected rollback probe callback")
    with db.engine.connect() as conn:
        tx=conn.begin()
        try:
            if operation is None:conn.execute(text("SELECT 1"))
            else:operation(conn)
            if not tx.is_active:raise RuntimeError("Probe ended its transaction")
        finally:
            if tx.is_active:tx.rollback()
        if conn.in_transaction():raise RuntimeError("Transaction remains active")
    return True
