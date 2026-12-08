from .inertia import deferred,key
def deferred_group(group,loaders,*,max_props=32):
    if not key(group) or not isinstance(loaders,dict) or type(max_props) is not int or not 1<=max_props<=100 or not 1<=len(loaders)<=max_props:raise ValueError("Invalid deferred group")
    if any(not key(name) or not callable(loader) for name,loader in loaders.items()):raise ValueError("Invalid deferred loader")
    return {name:deferred(loader,group=group) for name,loader in loaders.items()}
