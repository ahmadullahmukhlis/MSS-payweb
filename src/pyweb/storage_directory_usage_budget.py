def directory_usage(storage,directory=None,*,max_files=10000):
    if type(max_files) is not int or not 1<=max_files<=100000:raise ValueError("Invalid file budget")
    import os
    root=storage.root if directory is None else storage.path(directory)
    if not root.is_dir():raise NotADirectoryError(root)
    count=total=0
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[name for name in dirs if not (root.__class__(parent)/name).is_symlink()]
        for name in files:
            path=root.__class__(parent)/name
            if path.is_symlink() or not path.is_file():continue
            if count>=max_files:return {"files":count,"bytes":total,"truncated":True}
            count+=1
            total+=path.stat().st_size
    return {"files":count,"bytes":total,"truncated":False}
