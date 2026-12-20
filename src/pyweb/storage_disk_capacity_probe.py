import shutil

def capacity(storage,*,minimum_free_bytes=0,maximum_used_basis_points=None,usage=None):
    if type(minimum_free_bytes) is not int or minimum_free_bytes<0 or (maximum_used_basis_points is not None and (type(maximum_used_basis_points) is not int or not 0<=maximum_used_basis_points<=10000)):raise ValueError("Invalid capacity threshold")
    probe=shutil.disk_usage if usage is None else usage
    if not callable(probe):raise TypeError("Expected capacity probe")
    total,used,free=probe(storage.root)
    if any(type(v) is not int or v<0 for v in (total,used,free)) or used+free>total:raise ValueError("Invalid capacity reading")
    ready=free>=minimum_free_bytes
    if maximum_used_basis_points is not None:
        ready=ready and total>0 and used*10000<=total*maximum_used_basis_points
    return {"total":total,"used":used,"free":free,"ready":ready}
