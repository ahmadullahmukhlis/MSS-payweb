from dataclasses import dataclass
from email.message import EmailMessage
@dataclass(frozen=True)
class Attachment:
    filename:str
    content:bytes
    media_type:str="application/octet-stream"
    def __post_init__(self):
        if not isinstance(self.filename,str) or not self.filename or len(self.filename)>255 or any(ord(c)<32 or ord(c)==127 or c in "/\\" for c in self.filename): raise ValueError("Invalid filename")
        if not isinstance(self.content,bytes): raise TypeError("Expected bytes")
        import re
        if not isinstance(self.media_type,str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",self.media_type): raise ValueError("Invalid media type")

def attach_files(message,attachments,*,maximum=10485760,count_limit=20):
    if not isinstance(message,EmailMessage) or type(maximum) is not int or maximum<0 or type(count_limit) is not int or count_limit<0: raise ValueError("Invalid attachment budget")
    rows=[]
    existing=tuple(message.iter_attachments())
    total=0
    for part in existing:
        data=part.get_payload(decode=True)
        if not isinstance(data,bytes):raise ValueError("Unsupported existing attachment")
        total+=len(data)
    if total>maximum or len(existing)>count_limit:raise ValueError("Attachment budget exceeded")
    for item in attachments:
        if not isinstance(item,Attachment): raise TypeError("Expected Attachment")
        total+=len(item.content)
        if total>maximum or len(existing)+len(rows)>=count_limit: raise ValueError("Attachment budget exceeded")
        rows.append(item)
    for item in rows:
        major,minor=item.media_type.split("/")
        message.add_attachment(item.content,maintype=major,subtype=minor,filename=item.filename)
    return message

def attachment_size(item):
    if not isinstance(item,Attachment): raise TypeError('Expected attachment')
    return len(item.content)

def attachment_digest(item):
    import hashlib
    attachment_size(item)
    return hashlib.sha256(item.content).hexdigest()

def attachment_metadata(item):
    return {'filename':item.filename,'media_type':item.media_type,'bytes':attachment_size(item),'sha256':attachment_digest(item)}

def attachment_inventory(message,*,count_limit=100,maximum=10485760):
    if not isinstance(message,EmailMessage) or type(count_limit) is not int or not 0<=count_limit<=1000 or type(maximum) is not int or maximum<0: raise ValueError('Invalid inventory policy')
    result=[];total=0
    for part in message.iter_attachments():
        raw=part.get_payload(decode=True)
        if len(result)>=count_limit or not isinstance(raw,bytes): raise ValueError('Invalid attachment inventory')
        total+=len(raw)
        if total>maximum: raise ValueError('Attachment budget exceeded')
        result.append(Attachment(part.get_filename(),raw,part.get_content_type()))
    return tuple(result)

def attachment_names(message,**limits):
    return tuple(item.filename for item in attachment_inventory(message,**limits))

def attachment_report(message,**limits):
    rows=attachment_inventory(message,**limits)
    return {'count':len(rows),'bytes':sum(attachment_size(v) for v in rows),'files':tuple(attachment_metadata(v) for v in rows)}

def require_unique_attachments(attachments,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid attachment count')
    rows=tuple(islice(attachments,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,Attachment) for v in rows) or len({v.filename for v in rows})!=len(rows): raise ValueError('Duplicate or invalid attachments')
    return rows

def attach_unique(message,attachments,*,maximum=10485760,count_limit=20):
    existing=attachment_inventory(message,count_limit=count_limit,maximum=maximum);rows=require_unique_attachments(attachments,maximum=max(1,count_limit))
    require_unique_attachments((*existing,*rows),maximum=max(1,count_limit))
    return attach_files(message,rows,maximum=maximum,count_limit=count_limit)

def attachment_by_name(message,name,**limits):
    rows=[v for v in attachment_inventory(message,**limits) if v.filename==name]
    if len(rows)!=1: raise LookupError('Expected one matching attachment')
    return rows[0]

def verify_attachment(item,expected_digest):
    import hmac,re
    if not isinstance(expected_digest,str) or not re.fullmatch(r'[a-f0-9]{64}',expected_digest): raise ValueError('Invalid digest')
    return hmac.compare_digest(attachment_digest(item),expected_digest)

def attachment_total_bytes(attachments):
    return sum(attachment_size(v) for v in require_unique_attachments(attachments,maximum=1000))

def attachment_media_types(attachments):
    return tuple(dict.fromkeys(v.media_type for v in require_unique_attachments(attachments,maximum=1000)))

def attachment_select_media(attachments,media_types):
    if not isinstance(media_types,(list,tuple,set,frozenset)) or any(not isinstance(v,str) for v in media_types): raise ValueError('Invalid media types')
    return tuple(v for v in require_unique_attachments(attachments,maximum=1000) if v.media_type in media_types)

def attachment_require_media(attachments,media_types):
    rows=require_unique_attachments(attachments,maximum=1000)
    if len(attachment_select_media(rows,media_types))!=len(rows): raise ValueError('Attachment media denied')
    return rows

def attachment_require_each_size(attachments,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid size budget')
    rows=require_unique_attachments(attachments,maximum=1000)
    if any(attachment_size(v)>maximum for v in rows): raise ValueError('Attachment exceeds size budget')
    return rows

def attachment_remaining_bytes(message,*,maximum=10485760,count_limit=100):
    report=attachment_report(message,maximum=maximum,count_limit=count_limit)
    return maximum-report['bytes']

def attachment_remaining_count(message,*,maximum=10485760,count_limit=100):
    report=attachment_report(message,maximum=maximum,count_limit=count_limit)
    return count_limit-report['count']

def attachment_digest_map(attachments):
    return {v.filename:attachment_digest(v) for v in require_unique_attachments(attachments,maximum=1000)}

def attachment_verify_manifest(attachments,expected):
    import hmac,re
    if not isinstance(expected,dict) or len(expected)>1000 or any(not isinstance(v,str) or not re.fullmatch(r'[a-f0-9]{64}',v) for v in expected.values()): raise ValueError('Invalid manifest')
    actual=attachment_digest_map(attachments)
    return actual.keys()==expected.keys() and all(hmac.compare_digest(v,expected[k]) for k,v in actual.items())

def attach_with_policy(message,attachments,*,media_types,each_maximum,maximum=10485760,count_limit=20):
    rows=attachment_require_each_size(attachment_require_media(attachments,media_types),each_maximum)
    return attach_unique(message,rows,maximum=maximum,count_limit=count_limit)

def attachment_stream_budget(maximum):
    if type(maximum) is not int or not 0<=maximum<=100*1024*1024:raise ValueError("Invalid stream budget")
    return maximum

def attachment_stream_chunks(stream,*,chunk_size=65536):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576 or not callable(getattr(stream,"read",None)):raise ValueError("Invalid stream")
    while True:
        chunk=stream.read(chunk_size)
        if not isinstance(chunk,bytes) or len(chunk)>chunk_size:raise ValueError("Invalid stream chunk")
        if not chunk:return
        yield chunk

def attachment_read_stream(stream,*,maximum=10485760):
    maximum=attachment_stream_budget(maximum)
    if not callable(getattr(stream,"read",None)):raise ValueError("Invalid stream")
    result=bytearray()
    while True:
        requested=min(65536,maximum-len(result)+1)
        chunk=stream.read(requested)
        if not isinstance(chunk,bytes) or len(chunk)>requested:
            raise ValueError("Invalid stream chunk")
        if not chunk:return bytes(result)
        if len(result)+len(chunk)>maximum:raise ValueError("Attachment exceeds budget")
        result.extend(chunk)

def attachment_from_stream(filename,stream,*,media_type="application/octet-stream",maximum=10485760):
    Attachment(filename,b"",media_type)
    return Attachment(filename,attachment_read_stream(stream,maximum=maximum),media_type)

def attachment_verified_stream(filename,stream,expected,**policy):
    item=attachment_from_stream(filename,stream,**policy)
    if not verify_attachment(item,expected):raise ValueError("Attachment digest mismatch")
    return item

def _stream_plan(entries,count_limit,*,reserved=()):
    from itertools import islice
    if type(count_limit) is not int or not 0<=count_limit<=1000:
        raise ValueError("Invalid count")
    plan=[]
    names=set(reserved)
    for row in islice(entries,count_limit+1):
        if len(plan)>=count_limit or not isinstance(row,(list,tuple)) or len(row)!=3:
            raise ValueError("Invalid attachment stream inventory")
        name,stream,media=row
        Attachment(name,b"",media)
        if name in names:raise ValueError("Duplicate attachment name")
        if not callable(getattr(stream,"read",None)):raise ValueError("Invalid stream")
        names.add(name)
        plan.append((name,stream,media))
    return tuple(plan)

def attachment_stream_batch(entries,*,maximum=10485760,count_limit=20):
    maximum=attachment_stream_budget(maximum)
    plan=_stream_plan(entries,count_limit)
    rows=[];remaining=maximum
    for name,stream,media in plan:
        item=attachment_from_stream(name,stream,media_type=media,maximum=remaining)
        rows.append(item);remaining-=len(item.content)
    return tuple(rows)

def attachment_manifest_details(attachments):
    return {item.filename:attachment_metadata(item) for item in require_unique_attachments(attachments,maximum=1000)}

def attachment_require_manifest_details(attachments,expected):
    rows=require_unique_attachments(attachments,maximum=1000)
    if attachment_manifest_details(rows)!=expected:raise ValueError("Attachment manifest mismatch")
    return rows

def attach_verified_manifest(message,attachments,expected,**policy):
    return attach_unique(message,attachment_require_manifest_details(attachments,expected),**policy)

def attach_stream_batch(message,entries,*,maximum=10485760,count_limit=20):
    existing=attachment_inventory(message,maximum=maximum,count_limit=count_limit)
    remaining=maximum-sum(len(row.content) for row in existing)
    slots=count_limit-len(existing)
    if slots<1:raise ValueError("No attachment capacity")
    plan=_stream_plan(entries,slots,reserved=(row.filename for row in existing))
    return attach_unique(message,attachment_stream_batch(plan,maximum=remaining,count_limit=slots),maximum=maximum,count_limit=count_limit)


def attachment_scan_policy(scanner,*,maximum=10485760,count_limit=20):
    if not callable(scanner) or type(maximum) is not int or not 1<=maximum<=104857600 or type(count_limit) is not int or not 1<=count_limit<=100:raise ValueError("Invalid scan policy")
    return {"scanner":scanner,"maximum":maximum,"count_limit":count_limit}

def attachment_scan_selection(attachments,policy):
    policy=attachment_scan_policy(**policy)
    rows=require_unique_attachments(attachments,maximum=policy["count_limit"])
    if sum(len(v.content) for v in rows)>policy["maximum"]:raise ValueError("Attachment budget exceeded")
    return rows

def attachment_scan_results(attachments,policy):
    from .orm_tools import sync_call
    rows=attachment_scan_selection(attachments,policy)
    return {v.filename:sync_call(policy["scanner"],v) is True for v in rows}

def attachment_require_scan(attachments,policy):
    rows=attachment_scan_selection(attachments,policy)
    if not all(attachment_scan_results(rows,policy).values()):raise PermissionError("Attachment scan rejected")
    return rows

def attachment_scan_attach(message,attachments,policy):
    rows=attachment_require_scan(attachments,policy)
    return attach_unique(message,rows,maximum=policy["maximum"],count_limit=policy["count_limit"])

def attachment_scan_message(message,policy):
    rows=attachment_inventory(message,count_limit=policy["count_limit"],maximum=policy["maximum"])
    return attachment_scan_results(rows,policy)

def attachment_scan_report(attachments,policy):
    rows=attachment_scan_selection(attachments,policy);results=attachment_scan_results(rows,policy)
    return {"accepted":tuple(k for k,v in results.items() if v),"rejected":tuple(k for k,v in results.items() if not v),"bytes":sum(len(v.content) for v in rows)}

def attachment_scan_authorized(attachments,policy,*,actor,authorize):
    from .orm_tools import sync_call
    rows=attachment_scan_selection(attachments,policy)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,attachment_metadata(v)) is not True for v in rows):raise PermissionError("Attachment denied")
    return attachment_require_scan(rows,policy)

def attachment_scan_manifest(attachments,policy):
    rows=attachment_require_scan(attachments,policy)
    return attachment_digest_map(rows)

def attachment_scan_confirm(message,attachments,policy,expected):
    rows=attachment_scan_selection(attachments,policy)
    if not attachment_verify_manifest(rows,expected):raise ValueError("Attachment changed")
    return attachment_scan_attach(message,rows,policy)


async def attachment_async_scan_report(attachments,policy,*,concurrency=4,seconds=10,
                                       actor=None,authorize=None):
    """Authorize before scanning and return ordered, fail-closed outcomes.

    Each scanner has its own cooperative deadline. No message is changed.
    """
    import asyncio
    import inspect
    import math
    policy=attachment_scan_policy(**policy)
    rows=attachment_scan_selection(attachments,policy)
    if (type(concurrency) is not int or not 1<=concurrency<=16
            or type(seconds) not in (int,float) or not math.isfinite(seconds)
            or not 0<seconds<=300):
        raise ValueError("Invalid scan budget")
    async def invoke(fn,*args):
        result=fn(*args)
        return await result if inspect.isawaitable(result) else result
    if authorize is not None:
        if actor is None or not callable(authorize):
            raise PermissionError("Attachment denied")
        for item in rows:
            if await invoke(authorize,actor,attachment_metadata(item)) is not True:
                raise PermissionError("Attachment denied")
    work=iter(rows)
    outcomes={}
    async def worker():
        for item in work:
            try:
                timer=asyncio.timeout(seconds)
                async with timer:
                    decision=await invoke(policy["scanner"],item)
                if timer.expired():
                    raise TimeoutError("Scan deadline")
                outcomes[item.filename]="accepted" if decision is True else "rejected"
            except Exception:
                outcomes[item.filename]="error"
    async with asyncio.TaskGroup() as group:
        for _ in range(min(concurrency,len(rows))):
            group.create_task(worker())
    if len(outcomes)!=len(rows):
        raise asyncio.CancelledError("Scanner cancelled")
    return {"accepted":tuple(v.filename for v in rows if outcomes[v.filename]=="accepted"),
            "rejected":tuple(v.filename for v in rows if outcomes[v.filename]!="accepted"),
            "errors":tuple(v.filename for v in rows if outcomes[v.filename]=="error"),
            "bytes":sum(len(v.content) for v in rows)}


async def attachment_async_scan_attach(message,attachments,policy,**options):
    policy=attachment_scan_policy(**policy)
    rows=attachment_scan_selection(attachments,policy)
    report=await attachment_async_scan_report(rows,policy,**options)
    if report["rejected"]:
        raise PermissionError("Attachment scan rejected")
    return attach_unique(message,rows,maximum=policy["maximum"],count_limit=policy["count_limit"])
