"""Bounded, policy-gated presence inventory."""
from sqlalchemy import select
from .broadcast_shared_presence import Presence, PresenceMember
from .redis_broadcast import NAME

def member_page(service, user, channel, subject, *, after=None, limit=100):
    if not isinstance(service,Presence) or not isinstance(channel,str) or not NAME.fullmatch(channel):
        raise ValueError("Invalid presence service or channel")
    if not isinstance(subject,str) or not 1<=len(subject)<=160:
        raise ValueError("Invalid subject")
    if user is None or service.authorize(user,channel,subject) is not True:
        raise PermissionError("Presence denied")
    if type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid page limit")
    if after is not None and (not isinstance(after,str) or not 1<=len(after)<=160):
        raise ValueError("Invalid cursor")
    stmt=select(PresenceMember.subject).where(PresenceMember.channel==channel,
        PresenceMember.expires>int(service.clock())).distinct()
    if after is not None:stmt=stmt.where(PresenceMember.subject>after)
    with service.db.transaction() as s:
        rows=list(s.scalars(stmt.order_by(PresenceMember.subject).limit(limit+1)))
    return {"members":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}

def presence_page_validate(page):
    if not isinstance(page,dict) or set(page)!={'members','next_after'} or not isinstance(page['members'],list) or len(page['members'])>500 or any(not isinstance(v,str) or not 1<=len(v)<=160 for v in page['members']):raise ValueError('Invalid presence page')
    rows=page['members'];cursor=page['next_after']
    if rows!=sorted(set(rows)) or cursor is not None and (not rows or cursor!=rows[-1]):raise ValueError('Invalid cursor')
    return page

def presence_page_complete(page):
    return presence_page_validate(page)['next_after'] is None

def presence_page_count(page):
    return len(presence_page_validate(page)['members'])

def presence_page_contains(page,subject):
    if not isinstance(subject,str) or not 1<=len(subject)<=160:raise ValueError('Invalid subject')
    return subject in presence_page_validate(page)['members']

def presence_pages(service,user,channel,subject,*,after=None,limit=100,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page budget')
    for _ in range(max_pages):
        row=presence_page_validate(member_page(service,user,channel,subject,after=after,limit=limit))
        if after is not None and any(v<=after for v in row['members']):raise RuntimeError('Nonadvancing presence page')
        yield row
        if row['next_after'] is None:return
        after=row['next_after']

def presence_snapshot(pages,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=50000:raise ValueError('Invalid snapshot budget')
    rows=[];cursor=None;complete=False;count=0
    for page in islice(pages,101):
        if complete or count>=100:raise ValueError('Invalid page sequence')
        page=presence_page_validate(page);count+=1
        if rows and any(v<=rows[-1] for v in page['members']):raise ValueError('Overlapping presence pages')
        rows.extend(page['members'])
        if len(rows)>maximum:raise ValueError('Snapshot exceeds budget')
        cursor=page['next_after'];complete=cursor is None
    return {'members':tuple(rows),'next_after':cursor,'complete':complete,'pages':count}

def collect_presence(service,user,channel,subject,*,maximum=10000,**options):
    return presence_snapshot(presence_pages(service,user,channel,subject,**options),maximum=maximum)

def require_complete_presence(snapshot):
    if not isinstance(snapshot,dict) or snapshot.get('complete') is not True or snapshot.get('next_after') is not None:raise RuntimeError('Incomplete presence snapshot')
    rows=snapshot.get('members')
    if not isinstance(rows,tuple) or any(not isinstance(v,str) or not 1<=len(v)<=160 for v in rows) or rows!=tuple(sorted(set(rows))):raise ValueError('Invalid members')
    return rows

def presence_snapshot_changes(before,after):
    a,b=set(require_complete_presence(before)),set(require_complete_presence(after))
    return {'joined':tuple(sorted(b-a)),'left':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def presence_require_member(service,user,channel,subject,target,**options):
    if not isinstance(target,str) or not 1<=len(target)<=160:raise ValueError('Invalid target')
    for page in presence_pages(service,user,channel,subject,**options):
        if presence_page_contains(page,target):return True
    raise LookupError('Member not found within traversal budget')
