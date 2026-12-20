def parse_includes(value, allowed, *, maximum=20, max_depth=3):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1 or type(max_depth) is not int or max_depth<1:
        raise ValueError("Invalid includes")
    if not value.strip(): return ()
    if len(value)>16384:raise ValueError('Includes exceed budget')
    paths=tuple(part.strip() for part in value.split(',',maximum))
    if len(paths)>maximum or len(set(paths))!=len(paths):
        raise ValueError("Duplicate or excessive includes")
    for path in paths:
        segments=path.split(".")
        if len(segments)>max_depth or any(not segment.isidentifier() for segment in segments) or path not in allowed:
            raise ValueError("Unsupported include")
    return paths

def include_tree(paths,*,maximum=100,max_depth=8):
    from itertools import islice
    if isinstance(paths,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000 or type(max_depth) is not int or not 1<=max_depth<=32:raise ValueError('Invalid tree policy')
    paths=tuple(islice(paths,maximum+1))
    if len(paths)>maximum:raise ValueError('Too many includes')
    tree={}
    for path in paths:
        if not isinstance(path,str) or len(path)>1024:raise ValueError('Invalid include')
        segments=path.split('.')
        if len(segments)>max_depth or any(not segment.isidentifier() for segment in segments):raise ValueError('Invalid include')
        node=tree
        for segment in segments:
            node=node.setdefault(segment,{})
    return tree
