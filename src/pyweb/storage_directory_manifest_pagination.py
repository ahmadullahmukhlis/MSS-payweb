def inventory_page(storage,directory=None,*,after=None,limit=100,recursive=True,prefix=None):
    if type(limit) is not int or not 1<=limit<=1000 or type(recursive) is not bool:raise ValueError("Invalid page policy")
    for value in (after,prefix):
        if value is not None and (not isinstance(value,str) or len(value)>4096 or any(ord(c)<32 or ord(c)==127 for c in value)):raise ValueError("Invalid inventory filter")
    names=storage.files(directory) if recursive else storage.files(directory,recursive=False)
    selected=[name for name in names if (after is None or name>after) and (prefix is None or name.startswith(prefix))][:limit+1]
    entries=[{**storage.metadata(name),"name":name} for name in selected[:limit]]
    return {"entries":entries,"next_cursor":selected[limit-1] if len(selected)>limit else None}
