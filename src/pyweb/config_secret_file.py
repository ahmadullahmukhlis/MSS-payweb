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
    """Read a bounded inventory through one pinned directory descriptor.

    The root's ancestors must be trusted. This is not an atomic snapshot
    of file contents if another process modifies files in place.
    """
    import os
    from itertools import islice
    secret_size_limit(maximum);secret_size_limit(max_total)
    if isinstance(names,(str,bytes)):raise ValueError('Invalid names')
    rows=tuple(islice(names,101))
    if len(rows)>100:raise ValueError('Invalid names')
    for name in rows:secret_path_under_root(root,name)
    if len(set(rows))!=len(rows):raise ValueError('Invalid names')
    if owner is not None and (type(owner) is not int or owner<0):
        raise ValueError('Invalid file owner')
    if not rows:return {}
    if not hasattr(os,'O_NOFOLLOW') or not hasattr(os,'O_DIRECTORY'):
        raise NotImplementedError('Secure directory open unavailable')
    rootfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|getattr(os,'O_CLOEXEC',0))
    result={};remaining=max_total
    try:
        for name in rows:
            if remaining<=0:raise ValueError('Secret budget exceeded')
            limit=min(maximum,remaining)
            fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|getattr(os,'O_CLOEXEC',0),dir_fd=rootfd)
            try:
                before=secret_descriptor_policy(fd,maximum=limit,owner=owner)
                with os.fdopen(os.dup(fd),'rb') as stream:data=stream.read(limit+1)
                after=secret_descriptor_policy(fd,maximum=limit,owner=owner)
                if (len(data)!=before.st_size or before.st_size!=after.st_size
                        or before.st_mtime_ns!=after.st_mtime_ns or before.st_ctime_ns!=after.st_ctime_ns):
                    raise RuntimeError('Secret file changed during read')
                result[name]=secret_decode(data,maximum=limit)
                remaining-=len(data)
            finally:os.close(fd)
        return result
    finally:os.close(rootfd)

def secret_require_length(value,*,minimum=1,maximum=65536):
    secret_size_limit(maximum)
    if type(minimum) is not int or not 1<=minimum<=maximum or not isinstance(value,str) or not minimum<=len(value.encode('utf-8'))<=maximum or '\x00' in value: raise ValueError('Invalid secret length')
    return value

def secret_read_required(path,*,minimum=1,maximum=65536,owner=None):
    return secret_require_length(read_private_secret(path,maximum=maximum,owner=owner),minimum=minimum,maximum=maximum)

def secret_read_or_missing(root,name,**options):
    try: return read_secret_at(root,name,**options)
    except FileNotFoundError: return None

def secret_names(names):
    from itertools import islice
    if isinstance(names,(str,bytes)):raise ValueError('Expected names')
    rows=tuple(islice(names,101))
    if not 1<=len(rows)<=100:raise ValueError('Invalid inventory size')
    for name in rows:secret_path_under_root('.',name)
    if len(set(rows))!=len(rows):raise ValueError('Duplicate secret name')
    return rows

def secret_metadata(root,name,*,maximum=65536,owner=None):
    import os,stat
    secret_path_under_root(root,name);secret_size_limit(maximum)
    if not hasattr(os,'O_NOFOLLOW') or not hasattr(os,'O_DIRECTORY'):raise NotImplementedError('Secure directory open unavailable')
    rootfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=rootfd)
        try:
            info=secret_descriptor_policy(fd,maximum=maximum,owner=owner)
            return {'bytes':info.st_size,'owner':info.st_uid,'mode':stat.S_IMODE(info.st_mode)}
        finally:os.close(fd)
    finally:os.close(rootfd)

def secret_metadata_inventory(root,names,**options):
    return {name:secret_metadata(root,name,**options) for name in secret_names(names)}

def secret_readiness(root,names,**options):
    result={}
    for name in secret_names(names):
        try:secret_metadata(root,name,**options)
        except FileNotFoundError:result[name]='missing'
        except (OSError,ValueError):result[name]='denied'
        else:result[name]='ready'
    return result

def secret_require_ready(root,names,**options):
    report=secret_readiness(root,names,**options)
    if any(v!='ready' for v in report.values()):raise RuntimeError('Secret configuration unavailable')
    return report

def secret_mapping_policy(mapping):
    from collections.abc import Mapping
    import re
    if not isinstance(mapping,Mapping) or not 1<=len(mapping)<=100 or any(not isinstance(k,str) or not re.fullmatch(r'[A-Z][A-Z0-9_]{0,127}',k) for k in mapping):raise ValueError('Invalid secret configuration mapping')
    secret_names(mapping.values())
    return dict(mapping)

def load_secret_mapping(root,mapping,**options):
    rows=secret_mapping_policy(mapping);values=secret_file_inventory(root,rows.values(),**options)
    return {key:values[name] for key,name in rows.items()}

def secret_config_overlay(root,config,mapping,**options):
    from collections.abc import Mapping
    if not isinstance(config,Mapping):raise TypeError('Expected configuration')
    rows=secret_mapping_policy(mapping)
    if set(config)&rows.keys():raise ValueError('Secret configuration already defined')
    return {**config,**load_secret_mapping(root,rows,**options)}

def secret_config_readiness(root,mapping,**options):
    rows=secret_mapping_policy(mapping);report=secret_readiness(root,rows.values(),**options)
    return {key:report[name] for key,name in rows.items()}

def secret_require_unchanged_metadata(root,expected,**options):
    if not isinstance(expected,dict):raise ValueError('Expected metadata inventory')
    actual=secret_metadata_inventory(root,expected,**options)
    if actual!=expected:raise RuntimeError('Secret file metadata changed')
    return actual
