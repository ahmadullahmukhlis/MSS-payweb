def inventory_page(storage,directory=None,*,after=None,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid page size")
    if after is not None and not isinstance(after,str):raise ValueError("Invalid cursor")
    names=storage.files(directory)
    selected=[name for name in names if after is None or name>after][:limit+1]
    entries=[{"name":name,**storage.metadata(name)} for name in selected[:limit]]
    return {"entries":entries,"next_cursor":selected[limit-1] if len(selected)>limit else None}
