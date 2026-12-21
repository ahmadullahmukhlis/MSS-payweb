import base64,csv,hashlib,io,zipfile
from pathlib import PurePosixPath

def verify_record(path,*,max_bytes=536870912,max_members=20000,max_record_bytes=8388608):
    if any(type(v) is not int or v<1 for v in (max_bytes,max_members,max_record_bytes)):
        raise ValueError("Invalid wheel budget")
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        names={e.filename for e in entries}
        if len(entries)>max_members or len(names)!=len(entries) or sum(e.file_size for e in entries)>max_bytes:raise ValueError("Invalid wheel budget")
        files={e.filename:e for e in entries if not e.is_dir()}
        for name in names:
            p=PurePosixPath(name)
            if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in name or p.as_posix()!=name.rstrip("/") or not name.isprintable():
                raise ValueError("Invalid archive path")
        records=[name for name in files if name.endswith(".dist-info/RECORD")]
        if len(records)!=1:raise ValueError("Missing unique RECORD")
        record=records[0]
        if files[record].file_size>max_record_bytes:raise ValueError("RECORD budget exceeded")
        with archive.open(record) as stream:raw=stream.read(max_record_bytes+1)
        if len(raw)>max_record_bytes:raise ValueError("RECORD budget exceeded")
        seen=set()
        for row in csv.reader(io.StringIO(raw.decode("utf-8"))):
            if len(row)!=3:raise ValueError("Invalid RECORD row")
            name,digest,size=row
            if name in seen or name not in files:raise ValueError("Invalid RECORD entry")
            seen.add(name)
            if name==record:
                if digest or size:raise ValueError("Invalid RECORD self entry")
                continue
            sha=hashlib.sha256()
            count=0
            with archive.open(name) as stream:
                while chunk:=stream.read(65536):
                    count+=len(chunk)
                    if count>files[name].file_size:raise ValueError("Invalid wheel member size")
                    sha.update(chunk)
            expected="sha256="+base64.urlsafe_b64encode(sha.digest()).decode().rstrip("=")
            if digest!=expected or size!=str(count):raise ValueError("RECORD integrity mismatch")
        if seen!=set(files):raise ValueError("Unrecorded wheel files")
        return len(seen)

def verified_record_inventory(path,**limits):
    verify_record(path,**limits)
    with zipfile.ZipFile(path) as z:
        return {e.filename:e.file_size for e in z.infolist() if not e.is_dir()}

def wheel_file_names(path,**limits):
    return tuple(sorted(verified_record_inventory(path,**limits)))

def wheel_payload_bytes(path,**limits):
    return sum(v for k,v in verified_record_inventory(path,**limits).items() if not k.endswith('.dist-info/RECORD'))

def wheel_record_name(path,**limits):
    return next(k for k in verified_record_inventory(path,**limits) if k.endswith('.dist-info/RECORD'))

def wheel_missing_members(path,required,**limits):
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) for k in required): raise ValueError('Invalid members')
    actual=verified_record_inventory(path,**limits)
    return tuple(k for k in dict.fromkeys(required) if k not in actual)

def wheel_require_members(path,required,**limits):
    if wheel_missing_members(path,required,**limits): raise ValueError('Missing wheel members')
    return True

def wheel_extension_counts(path,**limits):
    from collections import Counter
    return dict(Counter(PurePosixPath(k).suffix for k in wheel_file_names(path,**limits)))

def wheel_largest_members(path,*,limit=10,**limits):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
    return tuple(sorted(verified_record_inventory(path,**limits).items(),key=lambda r:(-r[1],r[0]))[:limit])

def wheel_inventory_diff(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict): raise ValueError('Invalid inventory')
    return {'added':tuple(sorted(after.keys()-before.keys())),'removed':tuple(sorted(before.keys()-after.keys())),'size_changed':tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))}

def wheel_release_report(path,*,required=(),**limits):
    inventory=verified_record_inventory(path,**limits)
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) for k in required): raise ValueError('Invalid required members')
    missing=tuple(k for k in dict.fromkeys(required) if k not in inventory)
    return {'files':len(inventory),'missing':missing,'ready':not missing}
