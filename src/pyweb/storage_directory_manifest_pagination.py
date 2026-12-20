def inventory_page(storage,directory=None,*,after=None,limit=100,recursive=True,prefix=None):
    if type(limit) is not int or not 1<=limit<=1000 or type(recursive) is not bool:raise ValueError("Invalid page policy")
    for value in (after,prefix):
        if value is not None and (not isinstance(value,str) or len(value)>4096 or any(ord(c)<32 or ord(c)==127 for c in value)):raise ValueError("Invalid inventory filter")
    names=storage.files(directory) if recursive else storage.files(directory,recursive=False)
    selected=[name for name in names if (after is None or name>after) and (prefix is None or name.startswith(prefix))][:limit+1]
    entries=[{**storage.metadata(name),"name":name} for name in selected[:limit]]
    return {"entries":entries,"next_cursor":selected[limit-1] if len(selected)>limit else None}

def inventory_names(storage,directory=None,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid inventory budget")
    names=list(islice(storage.files(directory),maximum+1))
    if len(names)>maximum or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError("Invalid inventory")
    return tuple(sorted(names))

def filtered_names(storage,directory=None,*,prefix="",suffix="",maximum=10000):
    if not isinstance(prefix,str) or not isinstance(suffix,str):raise ValueError("Invalid filters")
    return tuple(n for n in inventory_names(storage,directory,maximum=maximum) if n.startswith(prefix) and n.endswith(suffix))

def inventory_count(storage,directory=None,**filters):
    return len(filtered_names(storage,directory,**filters))

def inventory_exists(storage,name,directory=None,**filters):
    return name in filtered_names(storage,directory,**filters)

def inventory_metadata(storage,names,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid metadata budget")
    names=list(islice(names,maximum+1))
    if len(names)>maximum or len(set(names))!=len(names):raise ValueError("Invalid selection")
    return tuple({**storage.metadata(name),"name":name} for name in names)

def filtered_page(storage,directory=None,*,after=None,limit=100,**filters):
    if type(limit) is not int or not 1<=limit<=1000 or (after is not None and not isinstance(after,str)):raise ValueError("Invalid page")
    selected=[n for n in filtered_names(storage,directory,**filters) if after is None or n>after][:limit+1]
    return {"entries":list(inventory_metadata(storage,selected[:limit])),"next_cursor":selected[limit-1] if len(selected)>limit else None}

def inventory_size(storage,directory=None,**filters):
    total=0
    for name in filtered_names(storage,directory,**filters):
        size=storage.metadata(name)["size"]
        if type(size) is not int or size<0:raise ValueError("Invalid file size")
        total+=size
    return total

def extension_counts(storage,directory=None,**filters):
    from pathlib import PurePosixPath
    from collections import Counter
    return dict(Counter(PurePosixPath(n).suffix.lower() for n in filtered_names(storage,directory,**filters)))

def largest_files(storage,directory=None,*,limit=10,**filters):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    import heapq
    entries=({**storage.metadata(n),"name":n} for n in filtered_names(storage,directory,**filters))
    return tuple(heapq.nsmallest(limit,entries,key=lambda x:(-x["size"],x["name"])))

def inventory_summary(storage,directory=None,**filters):
    names=filtered_names(storage,directory,**filters)
    from collections import Counter
    from pathlib import PurePosixPath
    total=0
    for name in names:
        size=storage.metadata(name)["size"]
        if type(size) is not int or size<0:raise ValueError("Invalid file size")
        total+=size
    return {"count":len(names),"bytes":total,"extensions":dict(Counter(PurePosixPath(n).suffix.lower() for n in names))}
