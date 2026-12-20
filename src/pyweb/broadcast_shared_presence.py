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

    @staticmethod
    def validate_membership(channel,connection,subject,ttl=60):
        if not all(isinstance(v,str) and 1<=len(v)<=n for v,n in ((channel,160),(connection,64),(subject,160))) or type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid membership")
        return channel,connection,subject,ttl

    def require_authorized(self,user,channel,subject):
        if user is None or not isinstance(channel,str) or not 1<=len(channel)<=160 or not isinstance(subject,str) or not 1<=len(subject)<=160 or self.authorize(user,channel,subject) is not True:raise PermissionError("Presence denied")
        return True

    def leave_authorized(self,user,channel,connection,subject):
        self.validate_membership(channel,connection,subject)
        self.require_authorized(user,channel,subject)
        return self.leave(channel,connection,subject)

    def member_page(self,user,channel,subject,*,after=None,limit=100):
        self.require_authorized(user,channel,subject)
        if type(limit) is not int or not 1<=limit<=500 or (after is not None and (not isinstance(after,str) or not 1<=len(after)<=160)):raise ValueError("Invalid page")
        conditions=[PresenceMember.channel==channel,PresenceMember.expires>int(self.clock())]
        if after is not None:conditions.append(PresenceMember.subject>after)
        with self.db.transaction() as s:
            rows=list(s.scalars(select(PresenceMember.subject).where(*conditions).distinct().order_by(PresenceMember.subject).limit(limit+1)))
        return {"members":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}

    def iter_member_pages(self,user,channel,subject,*,after=None,limit=100,max_pages=10):
        if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
        for _ in range(max_pages):
            page=self.member_page(user,channel,subject,after=after,limit=limit)
            cursor=page["next_after"]
            if cursor is not None and cursor==after:raise RuntimeError("Invalid cursor progression")
            yield page
            if cursor is None:return
            after=cursor

    def collect_members(self,user,channel,subject,**options):
        members=[];seen=set();cursor=None
        for page in self.iter_member_pages(user,channel,subject,**options):
            for member in page["members"]:
                if member not in seen:seen.add(member);members.append(member)
            cursor=page["next_after"]
        return {"members":members,"next_after":cursor}

    def member_report(self,user,channel,subject,**options):
        page=self.collect_members(user,channel,subject,**options)
        return {"channel":channel,"members":page["members"],"count":len(page["members"]),"complete":page["next_after"] is None,"next_after":page["next_after"]}

    def connection_status(self,user,channel,connection,subject):
        self.validate_membership(channel,connection,subject);self.require_authorized(user,channel,subject)
        now=int(self.clock())
        with self.db.transaction() as s:
            expires=s.scalar(select(PresenceMember.expires).where(PresenceMember.channel==channel,PresenceMember.connection==connection,PresenceMember.subject==subject))
        if expires is None:return None
        return {"active":expires>now,"expires":expires,"remaining":max(0,expires-now)}

    def require_live_connection(self,user,channel,connection,subject):
        result=self.connection_status(user,channel,connection,subject)
        if result is None or not result["active"]:raise LookupError("Live membership unavailable")
        return result

    def renew_or_expired(self,user,channel,connection,subject,*,ttl=60):
        self.validate_membership(channel,connection,subject,ttl)
        self.require_authorized(user,channel,subject)
        if not self.renew(user,channel,connection,subject,ttl=ttl):raise LookupError("Live membership unavailable")
        return True

