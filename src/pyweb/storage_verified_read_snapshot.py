import hashlib,hmac

def verified_read(storage,name,expected,*,max_bytes=1048576,expected_bytes=None):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    if type(max_bytes) is not int or not 0<=max_bytes<=2**31-2 or (expected_bytes is not None and (type(expected_bytes) is not int or not 0<=expected_bytes<=max_bytes)):raise ValueError("Invalid limit")
    digest=hashlib.sha256();data=bytearray()
    with storage.open_read(name) as stream:
        while True:
            size=min(65536,max_bytes-len(data)+1)
            chunk=stream.read(size)
            if not isinstance(chunk,bytes) or len(chunk)>size:raise IOError("Invalid storage read")
            if not chunk:break
            if len(data)+len(chunk)>max_bytes or (expected_bytes is not None and len(data)+len(chunk)>expected_bytes):raise ValueError("Object too large")
            digest.update(chunk);data.extend(chunk)
    if expected_bytes is not None and len(data)!=expected_bytes:raise ValueError("Object length mismatch")
    if not hmac.compare_digest(digest.hexdigest(),expected):raise ValueError("Object integrity mismatch")
    return bytes(data)

def validate_digest(value):
    if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):raise ValueError("Invalid digest")
    return value

def validate_snapshot_limit(max_bytes):
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216:raise ValueError("Invalid snapshot budget")
    return max_bytes

def read_snapshot(storage,name,*,max_bytes=1048576):
    validate_snapshot_limit(max_bytes)
    raw=bytearray()
    with storage.open_read(name) as stream:
        while True:
            size=min(65536,max_bytes-len(raw)+1)
            chunk=stream.read(size)
            if not isinstance(chunk,bytes) or len(chunk)>size:raise ValueError("Invalid storage read")
            if not chunk:break
            raw.extend(chunk)
            if len(raw)>max_bytes:raise ValueError("Oversized object")
    return bytes(raw)

def snapshot_manifest(raw):
    if not isinstance(raw,bytes):raise TypeError("Binary snapshot required")
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def require_snapshot(raw,expected,*,size=None):
    row=snapshot_manifest(raw)
    if size is not None and (type(size) is not int or size<0 or size!=row["bytes"]):raise ValueError("Object size mismatch")
    if not hmac.compare_digest(row["sha256"],validate_digest(expected)):raise ValueError("Object integrity mismatch")
    return raw

def read_verified(storage,name,expected,*,size=None,max_bytes=1048576):
    validate_digest(expected)
    return require_snapshot(read_snapshot(storage,name,max_bytes=max_bytes),expected,size=size)

def authorized_snapshot(storage,name,expected,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True:raise PermissionError("Read denied")
    return read_verified(storage,name,expected,**limits)

def verified_report(storage,name,expected,**limits):
    return {**snapshot_manifest(read_verified(storage,name,expected,**limits)),"verified":True}

def snapshot_difference(previous,current):
    a,b=map(snapshot_manifest,(previous,current))
    return {"changed":not hmac.compare_digest(a["sha256"],b["sha256"]),"byte_delta":b["bytes"]-a["bytes"]}

def verified_batch(storage,entries,*,actor,authorize,max_bytes=1048576,max_total=16777216):
    from .orm_tools import sync_call
    validate_snapshot_limit(max_bytes)
    validate_snapshot_limit(max_total)
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100:
        raise ValueError("Invalid snapshot batch")
    if actor is None or not callable(authorize):
        raise PermissionError("Read denied")
    rows=[]
    seen=set()
    for entry in entries:
        if not isinstance(entry,(list,tuple)) or len(entry)!=2:
            raise ValueError("Invalid snapshot entry")
        name,digest=entry
        if not isinstance(name,str) or not 1<=len(name)<=4096 or name in seen:
            raise ValueError("Invalid or repeated object")
        validate_digest(digest)
        seen.add(name)
        rows.append((name,digest))
    for name,_ in rows:
        if sync_call(authorize,actor,name) is not True:
            raise PermissionError("Read denied")
    result={}
    total=0
    for name,digest in rows:
        raw=read_verified(storage,name,digest,max_bytes=min(max_bytes,max_total-total))
        total+=len(raw)
        result[name]=raw
    return result

def snapshot(storage,name,*,max_bytes=1048576):
    data=read_snapshot(storage,name,max_bytes=max_bytes)
    return {"data":data,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}

def matches_digest(data,expected):
    if not isinstance(data,bytes):raise TypeError("Expected bytes")
    return hmac.compare_digest(hashlib.sha256(data).hexdigest(),validate_digest(expected))

def require_digest(data,expected):
    if not matches_digest(data,expected):raise ValueError("Object integrity mismatch")
    return data

def verified_text(storage,name,expected,*,max_bytes=1048576):
    return verified_read(storage,name,expected,max_bytes=max_bytes).decode("utf-8",errors="strict")

def verified_json(storage,name,expected,*,max_bytes=1048576):
    import json
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate JSON key")
            result[k]=v
        return result
    def reject(value):raise ValueError("Nonfinite JSON")
    import math
    def number(value):
        parsed=float(value)
        if not math.isfinite(parsed):raise ValueError("Nonfinite JSON")
        return parsed
    return json.loads(verified_text(storage,name,expected,max_bytes=max_bytes),object_pairs_hook=pairs,parse_constant=reject,parse_float=number)

def verified_slice(storage,name,expected,*,start,end,max_bytes=1048576):
    if type(start) is not int or type(end) is not int or not 0<=start<=end:raise ValueError("Invalid slice")
    data=verified_read(storage,name,expected,max_bytes=max_bytes)
    if end>len(data):raise ValueError("Slice outside object")
    return data[start:end]

def verified_metadata(storage,name,expected,*,max_bytes=1048576):
    data=verified_read(storage,name,expected,max_bytes=max_bytes)
    return {"bytes":len(data),"sha256":expected}

def compare_snapshots(left,right):
    return hmac.compare_digest(validate_digest(left["sha256"]),validate_digest(right["sha256"])) and left["bytes"]==right["bytes"]

def require_snapshot_size(storage,name,expected,*,size,max_bytes=1048576):
    if type(size) is not int or size<0:raise ValueError("Invalid expected size")
    data=verified_read(storage,name,expected,max_bytes=max_bytes)
    if len(data)!=size:raise ValueError("Object size mismatch")
    return data


def snapshot_entry(storage,name,*,max_bytes=1048576):
    row=snapshot(storage,name,max_bytes=max_bytes)
    return {'size':row['bytes'],'sha256':row['sha256']}


def snapshot_expected(entry,*,max_bytes=1048576):
    validate_snapshot_limit(max_bytes)
    if not isinstance(entry,dict) or set(entry)!={'size','sha256'} or type(entry['size']) is not int or not 0<=entry['size']<=max_bytes: raise ValueError('Invalid manifest entry')
    return {'size':entry['size'],'sha256':validate_digest(entry['sha256'])}


def read_manifest_entry(storage,name,entry,*,max_bytes=1048576):
    row=snapshot_expected(entry,max_bytes=max_bytes)
    return verified_read(storage,name,row['sha256'],max_bytes=max_bytes,expected_bytes=row['size'])


def read_manifest_text(storage,name,entry,**limits):
    return read_manifest_entry(storage,name,entry,**limits).decode('utf-8')


def snapshot_manifest_budget(entries,*,maximum=100, max_total=16777216):
    validate_snapshot_limit(max_total)
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(entries,dict) or len(entries)>maximum: raise ValueError('Invalid manifest inventory')
    rows={}
    for k,v in entries.items():
        if not isinstance(k,str) or not k: raise ValueError('Invalid object name')
        rows[k]=snapshot_expected(v,max_bytes=max_total)
    if sum(v['size'] for v in rows.values())>max_total: raise ValueError('Manifest byte budget exceeded')
    return rows


def read_manifest_batch(storage,entries,*,actor,authorize,max_total=16777216):
    from .orm_tools import sync_call
    rows=snapshot_manifest_budget(entries,max_total=max_total)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows): raise PermissionError('Read denied')
    return {k:read_manifest_entry(storage,k,v,max_bytes=v['size']) for k,v in rows.items()}


def snapshot_batch_metadata(storage,names,*,max_total=16777216):
    from itertools import islice
    validate_snapshot_limit(max_total)
    if isinstance(names,(str,bytes)): raise ValueError('Expected names')
    rows=tuple(islice(names,101))
    if len(rows)>100 or any(not isinstance(k,str) or not k for k in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid names')
    result={};total=0
    for k in rows:
        item=snapshot_entry(storage,k,max_bytes=max_total-total);result[k]=item;total+=item['size']
    return result


def snapshot_verified_response(storage,name,entry,*,actor,authorize,media_type='application/octet-stream',max_bytes=1048576):
    from .orm_tools import sync_call
    from starlette.responses import Response
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True: raise PermissionError('Read denied')
    raw=read_manifest_entry(storage,name,entry,max_bytes=max_bytes)
    return Response(raw,media_type=media_type,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})


def snapshot_compare_entry(storage,name,entry,**limits):
    row=snapshot_expected(entry,**limits)
    return snapshot_entry(storage,name,**limits)==row


def snapshot_manifest_digest(entries,**limits):
    import json
    rows=snapshot_manifest_budget(entries,**limits)
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def signed_snapshot_entries(signer,document,*,max_total=16777216):
    from .storage_authenticated_manifest import open_signed_manifest
    return snapshot_manifest_budget(open_signed_manifest(signer,document),max_total=max_total)

def signed_snapshot_names(signer,document,**limits):
    return tuple(m for m in signed_snapshot_entries(signer,document,**limits))

def signed_snapshot_require_entry(signer,document,name,**limits):
    rows=signed_snapshot_entries(signer,document,**limits)
    if not isinstance(name,str) or name not in rows: raise LookupError('Object not in manifest')
    return rows[name]

def signed_snapshot_read(storage,signer,document,name,*,actor,authorize,max_total=16777216):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True: raise PermissionError('Read denied')
    entry=signed_snapshot_require_entry(signer,document,name,max_total=max_total)
    return read_manifest_entry(storage,name,entry,max_bytes=entry['size'])

def signed_snapshot_batch(storage,signer,document,*,actor,authorize,max_total=16777216):
    rows=signed_snapshot_entries(signer,document,max_total=max_total)
    return read_manifest_batch(storage,rows,actor=actor,authorize=authorize,max_total=max_total)

def signed_snapshot_select(signer,document,names,**limits):
    rows=signed_snapshot_entries(signer,document,**limits)
    if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(k,str) or k not in rows for k in names) or len(set(names))!=len(names): raise ValueError('Invalid selection')
    return {k:rows[k] for k in names}

def signed_snapshot_read_selection(storage,signer,document,names,*,actor,authorize,max_total=16777216):
    rows=signed_snapshot_select(signer,document,names,max_total=max_total)
    return read_manifest_batch(storage,rows,actor=actor,authorize=authorize,max_total=max_total)

def signed_snapshot_report(signer,document,**limits):
    rows=signed_snapshot_entries(signer,document,**limits)
    return {'count':len(rows),'bytes':sum(v['size'] for v in rows.values()),'digest':snapshot_manifest_digest(rows,**limits)}

def signed_snapshot_attachment(storage,signer,document,name,*,filename,actor,authorize,max_total=16777216):
    from .http_content_disposition import download_response
    raw=signed_snapshot_read(storage,signer,document,name,actor=actor,authorize=authorize,max_total=max_total)
    response=download_response(raw,filename,maximum=max_total);response.headers['Cache-Control']='no-store'
    return response

def signed_snapshot_verify_all(storage,signer,document,*,actor,authorize,max_total=16777216):
    rows=signed_snapshot_batch(storage,signer,document,actor=actor,authorize=authorize,max_total=max_total)
    return {k:snapshot_manifest(v) for k,v in rows.items()}

def snapshot_select_entries(entries,names,*,max_total=16777216):
    rows=snapshot_manifest_budget(entries,max_total=max_total)
    if not isinstance(names,(list,tuple)) or len(names)>100 or len(set(names))!=len(names) or any(k not in rows for k in names):raise ValueError('Invalid selection')
    return {k:rows[k] for k in names}

def snapshot_selection_bytes(entries,names,**limits):
    return sum(v['size'] for v in snapshot_select_entries(entries,names,**limits).values())

def snapshot_require_selection_budget(entries,names,maximum,**limits):
    validate_snapshot_limit(maximum)
    rows=snapshot_select_entries(entries,names,**limits)
    if sum(v['size'] for v in rows.values())>maximum:raise ValueError('Selection exceeds budget')
    return rows

def snapshot_read_selection(storage,entries,names,*,actor,authorize,max_total=16777216):
    rows=snapshot_select_entries(entries,names,max_total=max_total)
    return read_manifest_batch(storage,rows,actor=actor,authorize=authorize,max_total=max_total)

def snapshot_selection_digest(entries,names,**limits):
    return snapshot_manifest_digest(snapshot_select_entries(entries,names,**limits),**limits)

def snapshot_require_manifest_digest(entries,expected,**limits):
    rows=snapshot_manifest_budget(entries,**limits)
    if not hmac.compare_digest(snapshot_manifest_digest(rows,**limits),validate_digest(expected)):raise ValueError('Manifest changed')
    return rows

def snapshot_confirmed_batch(storage,entries,expected,*,actor,authorize,max_total=16777216):
    rows=snapshot_require_manifest_digest(entries,expected,max_total=max_total)
    return read_manifest_batch(storage,rows,actor=actor,authorize=authorize,max_total=max_total)

def snapshot_manifest_changes(before,after,**limits):
    a,b=(snapshot_manifest_budget(v,**limits) for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def snapshot_read_changed(storage,before,after,*,actor,authorize,max_total=16777216):
    changes=snapshot_manifest_changes(before,after,max_total=max_total)
    return snapshot_read_selection(storage,after,[*changes['added'],*changes['changed']],actor=actor,authorize=authorize,max_total=max_total)

def snapshot_selection_report(entries,names,**limits):
    rows=snapshot_select_entries(entries,names,**limits)
    return {'count':len(rows),'bytes':sum(v['size'] for v in rows.values()),'digest':snapshot_manifest_digest(rows,**limits)}
