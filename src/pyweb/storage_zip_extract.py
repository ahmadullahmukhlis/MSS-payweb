from pathlib import Path,PurePosixPath
from zipfile import ZipFile
import hashlib,stat,shutil


def zip_policy(*,max_entries=1000,max_member=16777216,max_total=67108864,max_ratio=1000):
    if any(type(v) is not int for v in (max_entries,max_member,max_total,max_ratio)) or not 1<=max_entries<=10000 or not 1<=max_member<=max_total<=1073741824 or not 1<=max_ratio<=10000:raise ValueError('Invalid archive budget')
    return max_entries,max_member,max_total,max_ratio

def zip_member_path(name):
    if not isinstance(name,str) or not 1<=len(name)<=1024 or '\\' in name or ':' in name or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('Unsafe archive path')
    parts=name.removesuffix('/').split('/')
    if any(p in ('','.','..') or len(p)>255 for p in parts) or len(parts)>32:raise ValueError('Unsafe archive path')
    return PurePosixPath(*parts)

def zip_member_metadata(info,*,max_member,max_ratio):
    path=zip_member_path(info.filename);kind=stat.S_IFMT(info.external_attr>>16)
    if kind not in (0,stat.S_IFREG,stat.S_IFDIR) or info.flag_bits&1 or info.is_dir() and info.file_size or kind==stat.S_IFDIR and not info.is_dir() or kind==stat.S_IFREG and info.is_dir():raise ValueError('Unsupported archive member')
    if info.file_size>max_member or info.file_size>max_ratio*max(1,info.compress_size):raise ValueError('Archive member exceeds budget')
    return {'name':str(path),'member':info.filename,'bytes':info.file_size,'directory':info.is_dir()}

def zip_inventory(archive,**limits):
    max_entries,max_member,max_total,max_ratio=zip_policy(**limits);rows={};total=0
    for info in archive.infolist():
        if len(rows)>=max_entries:raise ValueError('Archive entry limit exceeded')
        row=zip_member_metadata(info,max_member=max_member,max_ratio=max_ratio);name=row['name'];total+=row['bytes']
        if name in rows or total>max_total:raise ValueError('Duplicate path or total budget exceeded')
        rows[name]=row
    for name in rows:
        if any(str(p) in rows and not rows[str(p)]['directory'] for p in PurePosixPath(name).parents):raise ValueError('File-directory collision')
    return rows

def zip_chunks(archive,row,*,chunk_size=65536):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576 or row['directory']:raise ValueError('Invalid member read')
    count=0
    with archive.open(row['member']) as stream:
        while chunk:=stream.read(chunk_size):
            count+=len(chunk)
            if count>row['bytes']:raise ValueError('Archive member length mismatch')
            yield chunk
    if count!=row['bytes']:raise ValueError('Archive member length mismatch')

def zip_manifest(path,**limits):
    with ZipFile(path) as z:
        rows=zip_inventory(z,**limits);result={}
        for name,row in rows.items():
            if row['directory']:continue
            digest=hashlib.sha256()
            for chunk in zip_chunks(z,row):digest.update(chunk)
            result[name]={'bytes':row['bytes'],'sha256':digest.hexdigest()}
        return result

def zip_read(path,name,*,maximum=1048576,**limits):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError('Invalid read budget')
    with ZipFile(path) as z:
        rows=zip_inventory(z,**limits);row=rows.get(str(zip_member_path(name)))
        if row is None or row['directory'] or row['bytes']>maximum:raise ValueError('Archive member unavailable')
        return b''.join(zip_chunks(z,row))

def zip_extract_new(path,root,name,**limits):
    root=Path(root).resolve(strict=True);relative=zip_member_path(name)
    if len(relative.parts)!=1 or not root.is_dir():raise ValueError('Expected new destination directory')
    with ZipFile(path) as z:
        rows=zip_inventory(z,**limits);target=root/str(relative);target.mkdir(mode=0o700)
        try:
            for member,row in rows.items():
                dest=target.joinpath(*PurePosixPath(member).parts)
                if row['directory']:dest.mkdir(parents=True,exist_ok=True);continue
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as output:
                    for chunk in zip_chunks(z,row):output.write(chunk)
        except BaseException:shutil.rmtree(target);raise
    return target

def zip_verify(path,expected,**limits):
    if not isinstance(expected,dict) or zip_manifest(path,**limits)!=expected:raise ValueError('Archive manifest mismatch')
    return True

def zip_extract_authorized(path,root,name,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True:raise PermissionError('Archive import denied')
    return zip_extract_new(path,root,name,**limits)



def zip_extract_verified(path,root,name,expected,*,actor,authorize,authorize_member,**limits):
    """Check the exact extracted bytes against a trusted manifest.

    The caller supplies authenticated manifest metadata and a trusted, private
    destination root. The destination is new; failed extraction is removed.
    This is rollback-on-failure, not atomic publication to concurrent readers.
    """
    import re,hmac,os
    from .orm_tools import sync_call
    root=Path(root).resolve(strict=True)
    relative=zip_member_path(name)
    if len(relative.parts)!=1 or not root.is_dir():raise ValueError("Expected new destination directory")
    if actor is None or not callable(authorize) or not callable(authorize_member):
        raise PermissionError("Archive import denied")
    if sync_call(authorize,actor,name) is not True:raise PermissionError("Archive import denied")
    if not isinstance(expected,dict) or len(expected)>10000:
        raise ValueError("Invalid expected archive manifest")
    snapshot={}
    for member,row in expected.items():
        if (str(zip_member_path(member))!=member or not isinstance(row,dict)
                or set(row)!={"bytes","sha256"} or type(row["bytes"]) is not int
                or not 0<=row["bytes"]<=1073741824 or not isinstance(row["sha256"],str)
                or not re.fullmatch(r"[a-f0-9]{64}",row["sha256"])):
            raise ValueError("Invalid expected archive metadata")
        snapshot[member]=dict(row)
    target=root/str(relative)
    with ZipFile(path) as z:
        rows=zip_inventory(z,**limits)
        files={member:row for member,row in rows.items() if not row["directory"]}
        if files.keys()!=snapshot.keys() or any(row["bytes"]!=snapshot[member]["bytes"] for member,row in files.items()):
            raise ValueError("Archive inventory mismatch")
        for member,row in rows.items():
            if sync_call(authorize_member,actor,name,member,row["directory"]) is not True:
                raise PermissionError("Archive member denied")
        target.mkdir(mode=0o700)
        try:
            for member,row in rows.items():
                dest=target.joinpath(*PurePosixPath(member).parts)
                if row["directory"]:
                    dest.mkdir(parents=True,exist_ok=True,mode=0o700)
                    continue
                dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                digest=hashlib.sha256()
                fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,"wb") as output:
                    for chunk in zip_chunks(z,row):
                        output.write(chunk)
                        digest.update(chunk)
                if not hmac.compare_digest(digest.hexdigest(),snapshot[member]["sha256"]):
                    raise ValueError("Archive member integrity mismatch")
        except BaseException:
            shutil.rmtree(target)
            raise
    return target
