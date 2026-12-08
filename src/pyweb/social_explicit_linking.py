from sqlalchemy import select,delete
from .social import SocialIdentity
from .auth import User

def link_verified(session,user_id,provider,subject,*,reauthenticated):
    if reauthenticated is not True:raise PermissionError("Recent reauthentication required")
    if provider not in ("google","github") or not isinstance(subject,str) or not 1<=len(subject)<=255:raise ValueError("Invalid verified identity")
    if session.get(User,user_id) is None:raise ValueError("Unknown user")
    existing=session.get(SocialIdentity,(provider,subject))
    if existing is not None:
        if existing.user_id!=user_id:raise PermissionError("Identity already linked")
        return False
    if session.scalar(select(SocialIdentity).where(SocialIdentity.provider==provider,SocialIdentity.user_id==user_id)) is not None:raise ValueError("Provider already linked")
    session.add(SocialIdentity(provider=provider,subject=subject,user_id=user_id))
    session.flush()
    return True

def unlink(session,user_id,provider,*,reauthenticated,password_available):
    if reauthenticated is not True or password_available is not True:raise PermissionError("Alternative login and recent authentication required")
    return session.execute(delete(SocialIdentity).where(SocialIdentity.user_id==user_id,SocialIdentity.provider==provider)).rowcount==1
