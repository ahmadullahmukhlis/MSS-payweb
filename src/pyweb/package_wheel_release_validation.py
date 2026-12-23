import email
from pathlib import Path,PurePosixPath
from zipfile import ZipFile

def validate_wheel(path,*,name,version,required=()):
    errors=[]
    with ZipFile(Path(path)) as wheel:
        names=wheel.namelist()
        if len(names)!=len(set(names)):errors.append("Duplicate archive entries")
        if any(PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts or "\\" in n for n in names):errors.append("Unsafe archive path")
        metadata=[n for n in names if n.endswith(".dist-info/METADATA")]
        if len(metadata)!=1:errors.append("Expected one metadata file")
        else:
            message=email.message_from_bytes(wheel.read(metadata[0]))
            normalize=lambda s:s.lower().replace("_","-") if s else ""
            if normalize(message.get("Name"))!=normalize(name):errors.append("Package name mismatch")
            if message.get("Version")!=version:errors.append("Package version mismatch")
            base=metadata[0].rsplit("/",1)[0]
            for file in ("WHEEL","RECORD"):
                if base+"/"+file not in names:errors.append("Missing "+file)
        errors.extend("Missing required entry: "+entry for entry in required if entry not in names)
    return {"valid":not errors,"errors":errors}

def wheel_archive_policy(*,max_entries=10000,max_member_bytes=67108864,max_total_bytes=268435456):
    if any(type(v) is not int or v<1 for v in (max_entries,max_member_bytes,max_total_bytes)) or max_entries>100000 or max_member_bytes>268435456 or max_total_bytes>1073741824:raise ValueError('Invalid archive budget')
    return {'max_entries':max_entries,'max_member_bytes':max_member_bytes,'max_total_bytes':max_total_bytes}

def wheel_member_path(name):
    if not isinstance(name,str) or not name or len(name)>1024 or '\\' in name or ':' in name or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('Unsafe archive member')
    parts=name.removesuffix('/').split('/')
    if any(p in ('','.','..') for p in parts):raise ValueError('Unsafe archive member')
    return tuple(parts)

def wheel_archive_inventory(path,**limits):
    import stat
    policy=wheel_archive_policy(**limits)
    with ZipFile(Path(path)) as archive:
        members=archive.infolist()
        if len(members)>policy['max_entries']:raise ValueError('Too many archive entries')
        result={};total=0;names=set()
        for member in members:
            key=wheel_member_path(member.filename);mode=member.external_attr>>16;kind=stat.S_IFMT(mode)
            if key in names or kind not in (0,stat.S_IFREG,stat.S_IFDIR) or member.flag_bits&1:raise ValueError('Unsafe or duplicate archive entry')
            names.add(key);total+=member.file_size
            if member.file_size>policy['max_member_bytes'] or total>policy['max_total_bytes']:raise ValueError('Archive exceeds size budget')
            result[member.filename]={'bytes':member.file_size,'compressed_bytes':member.compress_size,'directory':member.is_dir()}
        if any('/'.join(key[:i]) in result and not result['/'.join(key[:i])]['directory'] for key in names for i in range(1,len(key))):raise ValueError('Archive file-directory collision')
        return result

def wheel_archive_sizes(inventory):
    if not isinstance(inventory,dict) or any(not isinstance(v,dict) or any(type(v.get(k)) is not int or v[k]<0 for k in ('bytes','compressed_bytes')) for v in inventory.values()):raise ValueError('Invalid inventory')
    return {'entries':len(inventory),'bytes':sum(v['bytes'] for v in inventory.values()),'compressed_bytes':sum(v['compressed_bytes'] for v in inventory.values())}

def wheel_require_compression(inventory,*,maximum_ratio=1000):
    if type(maximum_ratio) is not int or not 1<=maximum_ratio<=10000:raise ValueError('Invalid compression ratio')
    wheel_archive_sizes(inventory)
    if any(v['bytes']>maximum_ratio*max(1,v['compressed_bytes']) for v in inventory.values()):raise ValueError('Archive compression budget exceeded')
    return inventory

def wheel_read_member(path,name,*,maximum=1048576,**limits):
    if type(maximum) is not int or not 1<=maximum<=67108864:raise ValueError('Invalid member budget')
    rows=wheel_archive_inventory(path,**limits)
    if name not in rows or rows[name]['directory'] or rows[name]['bytes']>maximum:raise ValueError('Member unavailable or oversized')
    with ZipFile(Path(path)) as archive,archive.open(name) as stream:
        raw=stream.read(maximum+1)
    if len(raw)!=rows[name]['bytes']:raise ValueError('Member size mismatch')
    return raw

def wheel_verify_crc(path,**limits):
    rows=wheel_archive_inventory(path,**limits);wheel_require_compression(rows)
    with ZipFile(Path(path)) as archive:
        for name,row in rows.items():
            if row['directory']:continue
            count=0
            with archive.open(name) as stream:
                while chunk:=stream.read(65536):
                    count+=len(chunk)
                    if count>row['bytes']:raise ValueError('Member exceeds expected size')
            if count!=row['bytes']:raise ValueError('Member size mismatch')
    return wheel_archive_sizes(rows)

def wheel_metadata_checked(path,**limits):
    rows=wheel_archive_inventory(path,**limits);names=[n for n in rows if n.endswith('.dist-info/METADATA') and n.count('/')==1]
    if len(names)!=1:raise ValueError('Expected one metadata member')
    message=email.message_from_bytes(wheel_read_member(path,names[0],**limits));result={}
    for key in ('Name','Version'):
        values=message.get_all(key,[])
        if len(values)!=1 or not values[0]:raise ValueError('Invalid metadata')
        result[key.lower()]=values[0]
    return result

def wheel_archive_report(path,*,name,version,required=(),**limits):
    inventory=wheel_archive_inventory(path,**limits);wheel_require_compression(inventory);wheel_metadata_checked(path,**limits);sizes=wheel_verify_crc(path,**limits);result=validate_wheel(path,name=name,version=version,required=required)
    return {**result,'sizes':sizes}

def require_safe_wheel(path,**options):
    result=wheel_archive_report(path,**options)
    if not result['valid']:raise ValueError('Wheel release validation failed')
    return result
