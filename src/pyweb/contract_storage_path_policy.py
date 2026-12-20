def path_parts(path):
    if not isinstance(path,str) or not path or len(path)>1024 or any(ord(c)<32 or ord(c)==127 for c in path) or any(c in path for c in "\\:"):
        raise ValueError("Invalid object path")
    parts=tuple(path.split("/"))
    if any(p in ("",".","..") for p in parts):
        raise ValueError("Invalid path segment")
    return parts

def object_basename(path):
    return path_parts(path)[-1]

def object_parent(path):
    return "/".join(path_parts(path)[:-1])

def join_object_path(parent,child):
    return "/".join(path_parts(parent)+path_parts(child))

def is_descendant(parent,child):
    a,b=path_parts(parent),path_parts(child)
    return len(b)>len(a) and b[:len(a)]==a
