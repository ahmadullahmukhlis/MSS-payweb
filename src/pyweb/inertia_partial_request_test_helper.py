from .inertia import key
def partial_headers(component,*,only=(),exclude=(),reset=(),version=None):
    if not isinstance(component,str) or not component or len(component)>200 or any(ord(c)<32 or ord(c)>126 for c in component):raise ValueError("Invalid component")
    headers={"X-Inertia":"true","X-Inertia-Partial-Component":component}
    for name,values in (("X-Inertia-Partial-Data",only),("X-Inertia-Partial-Except",exclude),("X-Inertia-Reset",reset)):
        values=tuple(values)
        if any(not key(v) for v in values):raise ValueError("Invalid prop key")
        if values:headers[name]=",".join(dict.fromkeys(values))
    if version is not None:headers["X-Inertia-Version"]=str(version)
    return headers
