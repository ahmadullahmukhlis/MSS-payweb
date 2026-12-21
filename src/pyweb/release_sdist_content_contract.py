import tarfile
from pathlib import PurePosixPath
from itertools import islice

def verify_sdist(path,*,required=("pyproject.toml","PKG-INFO"),max_members=20000,max_bytes=536870912,forbidden=()):
    if any(type(v) is not int or v<1 for v in (max_members,max_bytes)):
        raise ValueError("Invalid archive budget")
    def inventory(values):
        if isinstance(values,(str,bytes)):raise ValueError("Invalid archive manifest")
        rows=list(islice(values,max_members+1))
        if len(rows)>max_members:raise ValueError("Manifest budget exceeded")
        for value in rows:
            if not isinstance(value,str) or not value.isprintable() or not value:raise ValueError("Invalid manifest path")
            p=PurePosixPath(value)
            if not p.parts or p.is_absolute() or ".." in p.parts or "\\" in value or p.as_posix()!=value:
                raise ValueError("Invalid manifest path")
        return set(rows)
    required=inventory(required)
    forbidden=inventory(forbidden)
    if required&forbidden:raise ValueError("Conflicting archive policy")
    files=set()
    roots=set()
    seen=set()
    total=0
    with tarfile.open(path,"r:gz") as archive:
        for i,member in enumerate(archive):
            if i>=max_members:raise ValueError("Archive member budget exceeded")
            p=PurePosixPath(member.name)
            if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in member.name or not member.name.isprintable() or p.as_posix()!=member.name.rstrip("/"):raise ValueError("Unsafe archive path")
            if not (member.isfile() or member.isdir()):raise ValueError("Unsupported archive member")
            if p in seen:raise ValueError("Duplicate archive member")
            seen.add(p)
            roots.add(p.parts[0])
            if member.size<0:raise ValueError("Invalid member size")
            total+=member.size
            if total>max_bytes:raise ValueError("Archive size budget exceeded")
            if member.isfile():
                if len(p.parts)<2:raise ValueError("File outside distribution directory")
                files.add("/".join(p.parts[1:]))
    if len(roots)!=1 or not required<=files:raise ValueError("Incomplete source distribution")
    if files&forbidden:raise ValueError("Forbidden distribution file")
    return {"files":len(files),"bytes":total}

def sdist_inventory(path,*,max_members=20000,max_bytes=536870912):
    verify_sdist(path,required=(),max_members=max_members,max_bytes=max_bytes)
    result={}
    with tarfile.open(path,'r:gz') as archive:
        for i,member in enumerate(archive):
            if i>=max_members: raise ValueError('Archive member budget exceeded')
            if member.isfile(): result['/'.join(PurePosixPath(member.name).parts[1:])]=member.size
    return result

def sdist_file_names(path,**options):
    return tuple(sorted(sdist_inventory(path,**options)))

def sdist_file_count(path,**options):
    return len(sdist_inventory(path,**options))

def sdist_total_bytes(path,**options):
    return sum(sdist_inventory(path,**options).values())

def sdist_largest_files(path,*,limit=10,**options):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
    return tuple(sorted(sdist_inventory(path,**options).items(),key=lambda r:(-r[1],r[0]))[:limit])

def sdist_extension_counts(path,**options):
    from collections import Counter
    return dict(Counter(PurePosixPath(n).suffix for n in sdist_file_names(path,**options)))

def sdist_inventory_changes(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict): raise ValueError('Invalid inventory')
    return {'added':tuple(sorted(after.keys()-before.keys())),'removed':tuple(sorted(before.keys()-after.keys())),'size_changed':tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))}

def sdist_required_report(path,required,**options):
    if not isinstance(required,(list,tuple)) or len(required)>1000 or any(not isinstance(n,str) for n in required): raise ValueError('Invalid required files')
    actual=sdist_inventory(path,**options)
    return {'missing':tuple(n for n in dict.fromkeys(required) if n not in actual),'count':len(actual)}

def sdist_file_size_budget(path,*,maximum,**options):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid file budget')
    rows=sdist_inventory(path,**options)
    if any(v>maximum for v in rows.values()): raise ValueError('File size budget exceeded')
    return rows

def sdist_release_report(path,*,required=('pyproject.toml','PKG-INFO'),forbidden=(),max_members=20000,max_bytes=536870912):
    report=verify_sdist(path,required=required,forbidden=forbidden,max_members=max_members,max_bytes=max_bytes)
    return {**report,'extensions':sdist_extension_counts(path,max_members=max_members,max_bytes=max_bytes)}
