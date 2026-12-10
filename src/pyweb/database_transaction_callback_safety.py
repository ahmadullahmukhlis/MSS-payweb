from sqlalchemy import text
def verify_rollback(db):
    with db.engine.connect() as conn:
        tx=conn.begin()
        try:
            conn.execute(text("SELECT 1"))
        finally:tx.rollback()
        if conn.in_transaction():raise RuntimeError("Transaction remains active")
    return True
