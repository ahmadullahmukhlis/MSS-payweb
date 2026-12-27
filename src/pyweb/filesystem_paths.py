from pathlib import Path,PurePosixPath
import re,mimetypes
def _path(value):
    if not isinstance(value,str) or not value or any(ord(c)<32 or ord(c)==127 for c in value) or "\\" in value:raise ValueError("Invalid path")
    p=PurePosixPath(value)
    if not p.parts or p.is_absolute() or ".." in p.parts or ":" in value:raise ValueError("Expected relative path")
    return p
def normalize_relative(value):return str(_path(value))
def filename(value):return _path(value).name
def stem(value):return _path(value).stem
def suffix(value):return _path(value).suffix.lower()
def parent_path(value):return str(_path(value).parent)
def join_relative(*values):
    if not values:raise ValueError("Expected path")
    return str(PurePosixPath(*[_path(v) for v in values]))
def replace_extension(value,extension):
    if not isinstance(extension,str) or not re.fullmatch(r"\.[A-Za-z0-9]{1,16}",extension):raise ValueError("Invalid extension")
    return str(_path(value).with_suffix(extension))
def has_extension(value,extensions):return suffix(value) in {x.lower() for x in extensions}
def guessed_media_type(value):return mimetypes.guess_type(filename(value))[0] or "application/octet-stream"
def is_hidden(value):return any(p.startswith(".") for p in _path(value).parts)
def relative_depth(value):return len(_path(value).parts)
def resolve_under(root,value):
    base=Path(root).resolve()
    target=(base/str(_path(value))).resolve()
    if not target.is_relative_to(base):raise ValueError("Outside root")
    return target


def is_descendant(value, directory, *, inclusive=False):
    """Compare normalized relative path components, not string prefixes."""
    if type(inclusive) is not bool:
        raise TypeError("Expected boolean inclusive flag")
    path, parent = _path(value), _path(directory)
    return (inclusive and path == parent) or parent in path.parents

def path_parts(value):
    return _path(value).parts

def path_relative_to(value,directory):
    path,parent=_path(value),_path(directory)
    if path==parent or not path.is_relative_to(parent): raise ValueError("Not a child path")
    return str(path.relative_to(parent))

def path_common_parent(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected paths")
    rows=tuple(islice(values,1001))
    if not rows or len(rows)>1000: raise ValueError("Invalid path inventory")
    parents=[_path(v).parts[:-1] for v in rows]
    common=[]
    for group in zip(*parents):
        if len(set(group))!=1: break
        common.append(group[0])
    return "/".join(common) or None

def path_ancestors(value):
    return tuple(str(p) for p in _path(value).parents if str(p)!=".")

def path_with_name(value,name):
    new=_path(name)
    if len(new.parts)!=1: raise ValueError("Expected filename")
    return str(_path(value).with_name(new.name))

def path_inventory(values,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(values,(str,bytes)): raise ValueError("Invalid inventory policy")
    from collections.abc import Mapping
    if isinstance(values,Mapping):raise ValueError("Expected path sequence")
    try:rows=tuple(islice(iter(values),maximum+1))
    except TypeError:raise ValueError("Expected path sequence") from None
    if len(rows)>maximum: raise ValueError("Too many paths")
    normalized=tuple(map(normalize_relative,rows))
    if len(set(normalized))!=len(normalized): raise ValueError("Duplicate path")
    return normalized

def path_by_suffix(values):
    result={}
    for value in path_inventory(values):
        result.setdefault(suffix(value),[]).append(value)
    return {k:tuple(v) for k,v in result.items()}

def path_select_directory(values,directory):
    directory=normalize_relative(directory)
    return tuple(v for v in path_inventory(values) if is_descendant(v,directory))

def path_missing_files(root,values):
    return tuple(v for v in path_inventory(values) if not resolve_under(root,v).is_file())

def path_require_files(root,values):
    paths=tuple(resolve_under(root,v) for v in path_inventory(values))
    if len(set(paths))!=len(paths) or any(not p.is_file() for p in paths): raise ValueError("Expected distinct existing files")
    return paths


def path_rebase(value,source,target):
    return join_relative(target,path_relative_to(value,source))

def path_replace_prefix(values,source,target):
    return path_inventory(path_rebase(v,source,target) if is_descendant(v,source) else v for v in path_inventory(values))

def path_by_directory(values):
    result={}
    for value in path_inventory(values):
        result.setdefault(parent_path(value),[]).append(value)
    return {k:tuple(v) for k,v in result.items()}

def path_select_extensions(values,extensions):
    from itertools import islice
    if isinstance(extensions,(str,bytes)):raise ValueError("Invalid extension selection")
    rows=tuple(islice(extensions,101))
    if len(rows)>100 or any(not isinstance(ext,str) or not re.fullmatch(r"\.[A-Za-z0-9]{1,16}",ext) for ext in rows):
        raise ValueError("Invalid extension selection")
    selected=frozenset(ext.lower() for ext in rows)
    return tuple(v for v in path_inventory(values) if has_extension(v,selected))

def path_visible(values):
    return tuple(v for v in path_inventory(values) if not is_hidden(v))

def path_conflicts(values,*,case_insensitive=False):
    if type(case_insensitive) is not bool:
        raise TypeError("Expected boolean policy")
    from itertools import islice
    rows=tuple(islice(values,10001))
    if len(rows)>10000:
        raise ValueError("Path budget exceeded")
    seen={}
    for value in rows:
        path=normalize_relative(value)
        key=path.casefold() if case_insensitive else path
        seen.setdefault(key,[]).append(value)
    return {k:tuple(v) for k,v in seen.items() if len(v)>1}

def path_file_directory_conflicts(values):
    paths=path_inventory(values)
    inventory=set(paths)
    return tuple((ancestor,path) for path in paths for ancestor in path_ancestors(path) if ancestor in inventory)

def path_move_plan(values,source,target):
    paths=path_inventory(values)
    moved={p:path_rebase(p,source,target) for p in paths if is_descendant(p,source)}
    remaining=tuple(p for p in paths if p not in moved)
    final=path_inventory((*remaining,*moved.values()))
    if path_file_directory_conflicts(final):
        raise ValueError("File-directory collision")
    return moved

def path_existing_directories(root,values):
    return tuple(v for v in path_inventory(values) if resolve_under(root,v).is_dir())

def path_destination(root,value,*,overwrite=False):
    if type(overwrite) is not bool:
        raise TypeError("Expected boolean overwrite policy")
    target=resolve_under(root,value)
    if target.is_dir() or (target.exists() and not overwrite):
        raise ValueError("Destination occupied")
    return target

def path_top_level(value):
    return _path(value).parts[0]

def path_is_sibling(left,right):
    a,b=_path(left),_path(right)
    return a!=b and a.parent==b.parent

def path_without_extension(value):
    return str(_path(value).with_suffix(''))

def path_by_top_level(values):
    result={}
    for value in path_inventory(values): result.setdefault(path_top_level(value),[]).append(value)
    return {k:tuple(v) for k,v in result.items()}

def path_at_depth(values,depth):
    if type(depth) is not int or depth<1: raise ValueError('Invalid depth')
    return tuple(v for v in path_inventory(values) if relative_depth(v)==depth)

def path_select_names(values,names):
    if not isinstance(names,(tuple,list)) or len(names)>1000 or any(not isinstance(n,str) or len(_path(n).parts)!=1 for n in names): raise ValueError('Invalid filenames')
    selected={filename(n) for n in names}
    return tuple(v for v in path_inventory(values) if filename(v) in selected)

def path_inventory_diff(before,after):
    a,b=set(path_inventory(before)),set(path_inventory(after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def path_copy_plan(values,source,target):
    paths=path_inventory(values)
    plan={v:path_rebase(v,source,target) for v in paths if is_descendant(v,source)}
    final=path_inventory((*paths,*plan.values()))
    if path_file_directory_conflicts(final): raise ValueError('File-directory collision')
    return plan

def path_missing_directories(root,values):
    return tuple(v for v in path_inventory(values) if not resolve_under(root,v).is_dir())

def path_verify_destinations(root,values,*,overwrite=False):
    paths=path_inventory(values)
    if path_file_directory_conflicts(paths): raise ValueError('File-directory collision')
    result={v:path_destination(root,v,overwrite=overwrite) for v in paths}
    if len(set(result.values()))!=len(result): raise ValueError('Aliased destinations')
    return result
