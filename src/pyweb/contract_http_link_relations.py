import re
def parse_relation(value):
    if not isinstance(value,str) or len(value)>4096:
        raise ValueError("Invalid link")
    m=re.fullmatch(r'<([^<>\s]+)>;\s*rel="([A-Za-z0-9 _-]+)"',value)
    if not m:
        raise ValueError("Expected a simple link with quoted rel")
    return m.group(1),tuple(dict.fromkeys(m.group(2).lower().split()))
def relation_targets(links,relation):
    if not isinstance(relation,str) or not re.fullmatch(r"[A-Za-z0-9_-]+",relation):
        raise ValueError("Invalid relation")
    return tuple(url for url,rels in map(parse_relation,links) if relation.lower() in rels)
def relation_names(links):
    return tuple(sorted({rel for _,rels in map(parse_relation,links) for rel in rels}))
def has_relation(links,relation):
    return bool(relation_targets(links,relation))
def unique_relation_target(links,relation):
    targets=tuple(dict.fromkeys(relation_targets(links,relation)))
    if len(targets)>1:
        raise ValueError("Ambiguous relation")
    return targets[0] if targets else None
