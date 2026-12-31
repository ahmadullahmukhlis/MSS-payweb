"""Revoke installed standalone personal credentials during security-sensitive account changes."""
from sqlalchemy import inspect,delete
def revoke_personal_tokens(session,user_id):
    from .personal_tokens import PersonalToken
    connection=session.connection()
    if not inspect(connection).has_table(PersonalToken.__tablename__):return 0
    result=session.execute(delete(PersonalToken).where(PersonalToken.owner==user_id))
    try:return result.rowcount
    finally:result.close()
