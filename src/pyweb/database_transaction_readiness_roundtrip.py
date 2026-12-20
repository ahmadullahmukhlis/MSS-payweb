from sqlalchemy import text

def transaction_ready(db,*,attempts=1):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid readiness attempts")
    for _ in range(attempts):
        try:
            with db.transaction() as session:ready=session.scalar(text("SELECT 1"))==1
        except Exception:continue
        if ready:return True
    return False
