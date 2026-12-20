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
