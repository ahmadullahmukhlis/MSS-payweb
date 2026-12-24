import time
from .orm_tools import sync_call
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
        if sync_call(self.authorize,user,channel,subject) is not True:raise PermissionError("Presence denied")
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
        if sync_call(self.authorize,user,channel,subject) is not True:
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
        if user is None or sync_call(self.authorize,user,channel,subject) is not True:raise PermissionError("Presence denied")
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
        with self.db.transaction() as s:return list(s.scalars(select(PresenceMember.subject).where(PresenceMember.channel==channel,PresenceMember.expires>int(self.clock())).distinct().order_by(PresenceMember.subject).limit(limit)))
    def prune(self):
        with self.db.transaction() as s:return s.execute(delete(PresenceMember).where(PresenceMember.expires<=int(self.clock()))).rowcount

    @staticmethod
    def validate_membership(channel,connection,subject,ttl=60):
        if not all(isinstance(v,str) and 1<=len(v)<=n for v,n in ((channel,160),(connection,64),(subject,160))) or type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid membership")
        return channel,connection,subject,ttl

    def require_authorized(self,user,channel,subject):
        if user is None or not isinstance(channel,str) or not 1<=len(channel)<=160 or not isinstance(subject,str) or not 1<=len(subject)<=160 or sync_call(self.authorize,user,channel,subject) is not True:raise PermissionError("Presence denied")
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

def validate_membership(channel,connection,subject,ttl=60):
    if any(not isinstance(v,str) or not 1<=len(v)<=n or any(ord(c)<33 or ord(c)==127 for c in v) for v,n in ((channel,160),(connection,64),(subject,160))) or type(ttl) is not int or not 1<=ttl<=300:
        raise ValueError("Invalid membership")
    return channel,connection,subject,ttl

def require_membership_access(presence,user,channel,subject):
    if user is None or sync_call(presence.authorize,user,channel,subject) is not True:raise PermissionError("Presence denied")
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

def presence_connection_selection(presence,channel,subject,connections):
    from itertools import islice
    if isinstance(connections,(str,bytes)):raise ValueError("Expected connection selection")
    rows=tuple(islice(connections,101))
    if not rows or len(rows)>100 or len(set(rows))!=len(rows):raise ValueError("Invalid selection")
    for k in rows:presence.validate_membership(channel,k,subject)
    return rows

def presence_connection_inventory(presence,user,channel,subject,*,limit=100):
    presence.require_authorized(user,channel,subject)
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
    now=int(presence.clock())
    with presence.db.transaction() as s:
        rows=s.execute(select(PresenceMember.connection,PresenceMember.expires).where(PresenceMember.channel==channel,PresenceMember.subject==subject).order_by(PresenceMember.connection).limit(limit+1)).all()
    return {"connections":tuple({"id":k,"expires":v,"active":v>now} for k,v in rows[:limit]),"truncated":len(rows)>limit}

def presence_connection_counts(inventory):
    if inventory["truncated"]:raise ValueError("Incomplete inventory")
    rows=inventory["connections"]
    return {"total":len(rows),"active":sum(r["active"] for r in rows),"expired":sum(not r["active"] for r in rows)}

def presence_renew_batch(presence,user,channel,subject,connections,*,ttl=60):
    presence.require_authorized(user,channel,subject)
    rows=presence_connection_selection(presence,channel,subject,connections)
    for k in rows:presence.validate_membership(channel,k,subject,ttl)
    now=int(presence.clock())
    with presence.db.transaction() as s:
        with s.begin_nested():
            count=s.execute(update(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.subject==subject,PresenceMember.connection.in_(rows),PresenceMember.expires>now).values(expires=now+ttl)).rowcount
            if count!=len(rows):raise LookupError("Live connection selection changed")
        return count

def presence_leave_batch(presence,user,channel,subject,connections,*,confirmed=False):
    presence.require_authorized(user,channel,subject)
    if confirmed is not True:raise PermissionError("Confirmation required")
    rows=presence_connection_selection(presence,channel,subject,connections)
    with presence.db.transaction() as s:
        with s.begin_nested():
            count=s.execute(delete(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.subject==subject,PresenceMember.connection.in_(rows))).rowcount
            if count!=len(rows):raise LookupError("Connection selection changed")
        return count

def presence_active_connections(inventory):
    if inventory["truncated"]:raise ValueError("Incomplete inventory")
    return tuple(r["id"] for r in inventory["connections"] if r["active"])

def presence_expiring_connections(inventory,*,now,within=30):
    if type(now) is not int or type(within) is not int or within<0 or inventory["truncated"]:raise ValueError("Invalid window")
    return tuple(r["id"] for r in inventory["connections"] if now<r["expires"]<=now+within)

def presence_connection_changes(previous,current):
    if previous["truncated"] or current["truncated"]:raise ValueError("Incomplete inventory")
    a={r["id"]:r for r in previous["connections"]};b={r["id"]:r for r in current["connections"]}
    return {"joined":tuple(k for k in b if k not in a),"left":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def presence_connection_report(presence,user,channel,subject,*,limit=100):
    inventory=presence_connection_inventory(presence,user,channel,subject,limit=limit)
    return {**inventory,**presence_connection_counts(inventory)}

def presence_require_capacity(inventory,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid capacity")
    available=maximum-presence_connection_counts(inventory)["active"]
    if available<1:raise RuntimeError("Presence capacity reached")
    return available


def presence_connection_page(presence,user,channel,subject,*,after='',limit=100):
    validate_membership(channel,'inventory',subject);require_membership_access(presence,user,channel,subject)
    if not isinstance(after,str) or len(after)>64 or type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid page')
    now=int(presence.clock())
    with presence.db.transaction() as s:rows=list(s.execute(select(PresenceMember.connection,PresenceMember.expires).where(PresenceMember.channel==channel,PresenceMember.subject==subject,PresenceMember.connection>after,PresenceMember.expires>now).order_by(PresenceMember.connection).limit(limit+1)).all())
    return {'items':tuple({'connection':k,'expires':v} for k,v in rows[:limit]),'next':rows[limit-1][0] if len(rows)>limit else None,'now':now}

def presence_connection_validate(page):
    if not isinstance(page,dict) or set(page)!={'items','next','now'} or type(page['now']) is not int or not isinstance(page['items'],(list,tuple)) or len(page['items'])>500:raise ValueError('Invalid page')
    rows=page['items']
    if any(not isinstance(v,dict) or set(v)!={'connection','expires'} or not isinstance(v['connection'],str) or not 1<=len(v['connection'])<=64 or type(v['expires']) is not int or v['expires']<=page['now'] for v in rows) or any(a['connection']>=b['connection'] for a,b in zip(rows,rows[1:])) or page['next'] is not None and (not rows or page['next']!=rows[-1]['connection']):raise ValueError('Invalid connection inventory')
    return page

def presence_connection_remaining(page):
    row=presence_connection_validate(page)
    return {v['connection']:v['expires']-row['now'] for v in row['items']}

def presence_connection_expiring(page,*,within):
    if type(within) is not int or within<0:raise ValueError('Invalid horizon')
    return tuple(k for k,v in presence_connection_remaining(page).items() if v<=within)

def presence_page_connection_report(page):
    row=presence_connection_validate(page);remaining=presence_connection_remaining(row)
    return {'count':len(remaining),'minimum_ttl':min(remaining.values(),default=None),'complete':row['next'] is None}

def presence_connection_require_complete(page):
    row=presence_connection_validate(page)
    if row['next'] is not None:raise RuntimeError('Incomplete inventory')
    return row

def presence_page_connection_changes(previous,current):
    a,b=({v['connection']:v['expires'] for v in presence_connection_require_complete(p)['items']} for p in (previous,current))
    return {'joined':tuple(sorted(b.keys()-a.keys())),'left':tuple(sorted(a.keys()-b.keys())),'renewed':tuple(sorted(k for k in a.keys()&b.keys() if b[k]>a[k]))}

def presence_page_connection_selection(channel,subject,connections):
    validate_membership(channel,'inventory',subject)
    if not isinstance(connections,(list,tuple)) or not 1<=len(connections)<=500 or len(set(connections))!=len(connections):raise ValueError('Invalid selection')
    return tuple(validate_membership(channel,k,subject)[1] for k in connections)

def presence_renew_selection(presence,user,channel,subject,connections,*,ttl=60):
    rows=presence_page_connection_selection(channel,subject,connections);validate_membership(channel,'inventory',subject,ttl);require_membership_access(presence,user,channel,subject);now=int(presence.clock())
    with presence.db.transaction() as s:
        count=s.execute(update(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.subject==subject,PresenceMember.connection.in_(rows),PresenceMember.expires>now).values(expires=now+ttl)).rowcount
        if count!=len(rows):raise RuntimeError('Connection inventory changed')
    return count

def presence_leave_selection(presence,user,channel,subject,connections,*,confirmed=False):
    rows=presence_page_connection_selection(channel,subject,connections);require_membership_access(presence,user,channel,subject)
    if confirmed is not True:raise PermissionError('Confirmation required')
    with presence.db.transaction() as s:return s.execute(delete(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.subject==subject,PresenceMember.connection.in_(rows))).rowcount


def _presence_fleet_selection(presence,user,subject,entries,ttl=60):
    if not isinstance(presence,Presence) or not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100:
        raise ValueError("Invalid membership selection")
    rows=[]
    seen=set()
    for row in entries:
        if not isinstance(row,(list,tuple)) or len(row)!=2:
            raise ValueError("Invalid membership entry")
        channel,connection=row
        validate_membership(channel,connection,subject,ttl)
        key=(channel,connection)
        if key in seen:
            raise ValueError("Duplicate membership")
        seen.add(key)
        rows.append(key)
    for channel in dict.fromkeys(channel for channel,_ in rows):
        require_membership_access(presence,user,channel,subject)
    return tuple(rows)

def presence_renew_fleet(presence,user,subject,entries,*,ttl=60):
    """Renew a complete selection under one transaction and one time snapshot."""
    from sqlalchemy import tuple_
    from .reverb_presence_retention import presence_retention_cutoff
    rows=_presence_fleet_selection(presence,user,subject,entries,ttl)
    now=presence_retention_cutoff(presence)
    expires=now+ttl
    if expires>=2**31:
        raise ValueError("Invalid membership expiration")
    with presence.db.transaction() as s:
        count=s.execute(update(PresenceMember).where(
            PresenceMember.subject==subject,PresenceMember.expires>now,
            tuple_(PresenceMember.channel,PresenceMember.connection).in_(rows)
        ).values(expires=expires)).rowcount
        if count!=len(rows):
            raise LookupError("Live membership selection unavailable")
    return {"renewed":count,"expires":expires}

def presence_leave_fleet(presence,user,subject,entries,*,confirmed=False):
    from sqlalchemy import tuple_
    if confirmed is not True:
        raise PermissionError("Confirmation required")
    rows=_presence_fleet_selection(presence,user,subject,entries)
    with presence.db.transaction() as s:
        count=s.execute(delete(PresenceMember).where(PresenceMember.subject==subject,
            tuple_(PresenceMember.channel,PresenceMember.connection).in_(rows))).rowcount
        if count!=len(rows):
            raise LookupError("Membership selection unavailable")
    return {"removed":count}
