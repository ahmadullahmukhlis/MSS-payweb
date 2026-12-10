from sqlalchemy import text
def transaction_ready(db):
    try:
        with db.transaction() as session:
            return session.scalar(text("SELECT 1"))==1
    except Exception:return False
