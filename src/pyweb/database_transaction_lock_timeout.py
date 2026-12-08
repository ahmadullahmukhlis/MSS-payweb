from sqlalchemy import text

def lock_timeout(session,milliseconds):
    if type(milliseconds) is not int or not 1<=milliseconds<=3600000:raise ValueError("Invalid timeout")
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    session.execute(text("SELECT set_config('lock_timeout', :duration, true)"),{"duration":str(milliseconds)+"ms"})
