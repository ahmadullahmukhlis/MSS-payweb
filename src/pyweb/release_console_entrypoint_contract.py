from importlib.metadata import distribution
def verify_entrypoints(name,expected,*,lookup=distribution):
    dist=lookup(name)
    found={}
    for entry in dist.entry_points:
        if entry.group!="console_scripts":continue
        if entry.name in found:raise ValueError("Duplicate console entry point")
        found[entry.name]=entry.value
    if any(found.get(key)!=value for key,value in expected.items()):raise ValueError("Console entry point mismatch")
    return dict(sorted(found.items()))
