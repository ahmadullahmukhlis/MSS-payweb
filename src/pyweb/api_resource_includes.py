def parse_includes(value, allowed, *, maximum=20, max_depth=3):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1 or type(max_depth) is not int or max_depth<1:
        raise ValueError("Invalid includes")
    if not value.strip(): return ()
    paths=tuple(part.strip() for part in value.split(","))
    if len(paths)>maximum or len(set(paths))!=len(paths):
        raise ValueError("Duplicate or excessive includes")
    for path in paths:
        segments=path.split(".")
        if len(segments)>max_depth or any(not segment.isidentifier() for segment in segments) or path not in allowed:
            raise ValueError("Unsupported include")
    return paths

def include_tree(paths):
    tree={}
    for path in paths:
        node=tree
        for segment in path.split("."):
            node=node.setdefault(segment,{})
    return tree
