from pathlib import Path

def read_secret_file(path, *, maximum=65536, encoding="utf-8"):
    if type(maximum) is not int or not 1<=maximum<=1048576:
        raise ValueError("Invalid secret size limit")
    with Path(path).open("rb") as stream:
        data=stream.read(maximum+1)
    if not data or len(data)>maximum:
        raise ValueError("Empty or oversized secret")
    value=data.decode(encoding).removesuffix("\n").removesuffix("\r")
    if not value or "\x00" in value: raise ValueError("Invalid secret")
    return value

def secret_size_limit(maximum):
    if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError('Invalid secret size limit')
    return maximum

def secret_decode(data,*,maximum=65536,encoding='utf-8'):
    secret_size_limit(maximum)
    if not isinstance(data,bytes) or not 1<=len(data)<=maximum or encoding not in ('utf-8','ascii'): raise ValueError('Invalid secret data')
    value=data.decode(encoding).removesuffix('\n').removesuffix('\r')
    if not value or '\x00' in value: raise ValueError('Invalid secret')
    return value

def secret_descriptor_policy(fd,*,maximum=65536,owner=None,private=True):
    import os,stat
    secret_size_limit(maximum)
    if type(private) is not bool or owner is not None and (type(owner) is not int or owner<0): raise ValueError('Invalid file policy')
    info=os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or not 1<=info.st_size<=maximum or private and info.st_mode&0o077 or owner is not None and info.st_uid!=owner: raise PermissionError('Secret file policy denied')
    return info

def read_private_secret(path,*,maximum=65536,owner=None,encoding='utf-8'):
    import os
    secret_size_limit(maximum)
    if not hasattr(os,'O_NOFOLLOW'): raise NotImplementedError('No-follow open unavailable')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|getattr(os,'O_CLOEXEC',0))
    try:
        secret_descriptor_policy(fd,maximum=maximum,owner=owner)
        with os.fdopen(os.dup(fd),'rb') as stream: data=stream.read(maximum+1)
        return secret_decode(data,maximum=maximum,encoding=encoding)
    finally: os.close(fd)

def secret_path_under_root(root,name):
    from pathlib import Path
    if not isinstance(name,str) or not name or len(name)>255 or name in ('.','..') or '/' in name or '\\' in name or '\x00' in name: raise ValueError('Expected a single filename')
    return Path(root)/name

def read_secret_at(root,name,*,maximum=65536,owner=None,encoding='utf-8'):
    import os
    secret_path_under_root(root,name);secret_size_limit(maximum)
    if not hasattr(os,'O_NOFOLLOW') or not hasattr(os,'O_DIRECTORY'): raise NotImplementedError('Secure directory open unavailable')
    rootfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|getattr(os,'O_CLOEXEC',0))
    try:
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|getattr(os,'O_CLOEXEC',0),dir_fd=rootfd)
        try:
            secret_descriptor_policy(fd,maximum=maximum,owner=owner)
            with os.fdopen(os.dup(fd),'rb') as stream: return secret_decode(stream.read(maximum+1),maximum=maximum,encoding=encoding)
        finally: os.close(fd)
    finally: os.close(rootfd)

def secret_file_inventory(root,names,*,maximum=65536,owner=None,max_total=1048576):
    from itertools import islice
    secret_size_limit(maximum);secret_size_limit(max_total)
    if isinstance(names,(str,bytes)): raise ValueError('Invalid names')
    rows=tuple(islice(names,101))
    if len(rows)>100 or any(not isinstance(n,str) for n in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid names')
    result={};remaining=max_total
    for name in rows:
        if remaining<=0: raise ValueError('Secret budget exceeded')
        value=read_secret_at(root,name,maximum=min(maximum,remaining),owner=owner);remaining-=len(value.encode('utf-8'));result[name]=value
    return result

def secret_require_length(value,*,minimum=1,maximum=65536):
    secret_size_limit(maximum)
    if type(minimum) is not int or not 1<=minimum<=maximum or not isinstance(value,str) or not minimum<=len(value.encode('utf-8'))<=maximum or '\x00' in value: raise ValueError('Invalid secret length')
    return value

def secret_read_required(path,*,minimum=1,maximum=65536,owner=None):
    return secret_require_length(read_private_secret(path,maximum=maximum,owner=owner),minimum=minimum,maximum=maximum)

def secret_read_or_missing(root,name,**options):
    try: return read_secret_at(root,name,**options)
    except FileNotFoundError: return None
