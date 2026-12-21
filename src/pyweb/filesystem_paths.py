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
    rows=tuple(islice(values,maximum+1))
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
