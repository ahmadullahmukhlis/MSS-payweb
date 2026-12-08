from sqlalchemy import delete
from .accounts import AccountAction

def revoke_actions(session,user_id,purpose):
    if purpose not in ("verify-email","reset-password","mfa-enroll"):raise ValueError("Invalid action purpose")
    return session.execute(delete(AccountAction).where(AccountAction.user_id==user_id,AccountAction.purpose==purpose)).rowcount
