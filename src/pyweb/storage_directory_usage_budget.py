import os
from pathlib import Path

def directory_usage(storage,directory=None,*,max_files=10000,max_bytes=None):
    if type(max_files) is not int or not 1<=max_files<=100000 or (max_bytes is not None and (type(max_bytes) is not int or max_bytes<0)):raise ValueError("Invalid usage budget")
    root=storage.root if directory is None else storage.path(directory)
    if not root.is_dir():raise NotADirectoryError(root)
    count=total=0
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(name for name in dirs if not name.startswith(".pyweb-upload-") and not (Path(parent)/name).is_symlink())
        for name in sorted(files):
            path=Path(parent)/name
            if name.startswith(".pyweb-upload-") or path.is_symlink() or not path.is_file():continue
            try:size=path.stat().st_size
            except FileNotFoundError:continue
            if count>=max_files or (max_bytes is not None and total+size>max_bytes):return {"files":count,"bytes":total,"truncated":True}
            count+=1;total+=size
    return {"files":count,"bytes":total,"truncated":False}
