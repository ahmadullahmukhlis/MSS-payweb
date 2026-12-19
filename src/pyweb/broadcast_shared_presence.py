import time
from sqlalchemy import String,Integer,delete,select,update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model

class PresenceMember(Model):
    __tablename__="pyweb_presence_members"
    channel:Mapped[str]=mapped_column(String(160),primary_key=True)
    connection:Mapped[str]=mapped_column(String(64),primary_key=True)
    subject:Mapped[str]=mapped_column(String(160))
    expires:Mapped[int]=mapped_column(Integer,index=True)

class Presence:
    def __init__(self,db,authorize,*,clock=time.time):
        self.db,self.authorize,self.clock=db,authorize,clock
    def join(self,user,channel,connection,subject,*,ttl=60):
        if user is None or not all(isinstance(v,str) and 1<=len(v)<=n for v,n in ((channel,160),(connection,64),(subject,160))) or type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid membership")
        if self.authorize(user,channel,subject) is not True:raise PermissionError("Presence denied")
        for attempt in range(2):
            try:
                with self.db.transaction() as s:
                    match=(PresenceMember.channel==channel,PresenceMember.connection==connection)
                    changed=s.execute(update(PresenceMember).where(*match,PresenceMember.subject==subject).values(expires=int(self.clock())+ttl)).rowcount
                    if changed==1:return
                    if s.scalar(select(PresenceMember.subject).where(*match)) is not None:
                        raise PermissionError("Connection ownership mismatch")
                    s.add(PresenceMember(channel=channel,connection=connection,subject=subject,expires=int(self.clock())+ttl))
                    s.flush()
                return
            except IntegrityError:
                if attempt:raise
    def renew(self,user,channel,connection,subject,*,ttl=60):
        """Refresh only a live membership owned by this authenticated subject."""
        if user is None or not all(isinstance(v,str) and 1<=len(v)<=n for v,n in ((channel,160),(connection,64),(subject,160))) or type(ttl) is not int or not 1<=ttl<=300:
            raise ValueError("Invalid membership")
        if self.authorize(user,channel,subject) is not True:
            raise PermissionError("Presence denied")
        now=int(self.clock())
        with self.db.transaction() as s:
            changed=s.execute(update(PresenceMember).where(PresenceMember.channel==channel,
                PresenceMember.connection==connection,PresenceMember.subject==subject,
                PresenceMember.expires>now).values(expires=now+ttl)).rowcount
            return changed==1
    def leave(self,channel,connection,subject):
        with self.db.transaction() as s:return s.execute(delete(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.connection==connection,PresenceMember.subject==subject)).rowcount==1
    def members(self,user,channel,subject,*,limit=100):
        if user is None or self.authorize(user,channel,subject) is not True:raise PermissionError("Presence denied")
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
        with self.db.transaction() as s:return list(s.scalars(select(PresenceMember.subject).where(PresenceMember.channel==channel,PresenceMember.expires>int(self.clock())).distinct().order_by(PresenceMember.subject).limit(limit)))
    def prune(self):
        with self.db.transaction() as s:return s.execute(delete(PresenceMember).where(PresenceMember.expires<=int(self.clock()))).rowcount

def validate_membership(channel,connection,subject,ttl=60):
    if any(not isinstance(v,str) or not 1<=len(v)<=n or any(ord(c)<33 or ord(c)==127 for c in v) for v,n in ((channel,160),(connection,64),(subject,160))) or type(ttl) is not int or not 1<=ttl<=300:
        raise ValueError("Invalid membership")
    return channel,connection,subject,ttl

def require_membership_access(presence,user,channel,subject):
    if user is None or presence.authorize(user,channel,subject) is not True:raise PermissionError("Presence denied")
    return True

def join_checked(presence,user,channel,connection,subject,*,ttl=60):
    validate_membership(channel,connection,subject,ttl)
    require_membership_access(presence,user,channel,subject)
    return presence.join(user,channel,connection,subject,ttl=ttl)

def renew_checked(presence,user,channel,connection,subject,*,ttl=60):
    validate_membership(channel,connection,subject,ttl)
    require_membership_access(presence,user,channel,subject)
    return presence.renew(user,channel,connection,subject,ttl=ttl)

def leave_checked(presence,user,channel,connection,subject):
    validate_membership(channel,connection,subject)
    require_membership_access(presence,user,channel,subject)
    return presence.leave(channel,connection,subject)

def member_page(presence,user,channel,subject,*,limit=100):
    validate_membership(channel,"inventory",subject)
    if type(limit) is not int or not 1<=limit<=499:raise ValueError("Invalid limit")
    require_membership_access(presence,user,channel,subject)
    rows=presence.members(user,channel,subject,limit=limit+1)
    return {"members":tuple(rows[:limit]),"truncated":len(rows)>limit}

def member_report(page):
    return {"count":len(page["members"]),"truncated":page["truncated"]}

def require_complete_page(page):
    if page["truncated"] is not False:raise RuntimeError("Presence inventory truncated")
    return tuple(page["members"])

def member_changes(previous,current):
    a,b=map(set,(require_complete_page(previous),require_complete_page(current)))
    return {"joined":tuple(sorted(b-a)),"left":tuple(sorted(a-b))}

def prune_authorized(presence,*,actor,authorize,confirmed):
    if confirmed is not True or actor is None or not callable(authorize) or authorize(actor,"prune") is not True:raise PermissionError("Prune denied")
    return presence.prune()
