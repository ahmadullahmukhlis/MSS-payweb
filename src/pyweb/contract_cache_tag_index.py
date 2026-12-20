def _tags(tags):
    if not isinstance(tags,(list,tuple)) or len(tags)>10000 or any(not isinstance(t,str) or not t or len(t)>256 for t in tags):
        raise ValueError("Invalid tags")
    return tuple(dict.fromkeys(tags))

def normalized_tags(tags):
    return tuple(sorted(_tags(tags)))

def shared_tags(left,right):
    return tuple(sorted(set(_tags(left))&set(_tags(right))))

def missing_tags(required,actual):
    return tuple(sorted(set(_tags(required))-set(_tags(actual))))

def matches_all_tags(required,actual):
    return not missing_tags(required,actual)

def matches_any_tag(required,actual):
    return bool(shared_tags(required,actual))
