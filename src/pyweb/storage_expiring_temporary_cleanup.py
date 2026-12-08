import time
from pathlib import Path

def cleanup_uploads(storage,*,older_than,limit=100,confirmed=False,clock=time.time):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid cleanup policy")
    cutoff=clock()-older_than
    selected=[]
    for path in storage.root.rglob(".pyweb-upload-*"):
        if len(selected)>=limit:break
        if path.is_symlink() or not path.is_file():continue
        relative=path.relative_to(storage.root).as_posix()
        try:
            checked=storage.path(relative)
            if checked.stat().st_mtime<cutoff:selected.append(relative)
        except (ValueError,FileNotFoundError):continue
    deleted=0
    if confirmed is True:
        for name in selected:
            try:
                path=storage.path(name)
                if path.stat().st_mtime<cutoff:
                    path.unlink()
                    deleted+=1
            except FileNotFoundError:continue
    return {"selected":selected,"deleted":deleted}
