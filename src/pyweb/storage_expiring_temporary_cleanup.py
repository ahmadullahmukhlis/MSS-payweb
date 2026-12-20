import os
import stat
import time
from math import isfinite
from pathlib import Path

def cleanup_uploads(storage,*,older_than,limit=100,confirmed=False,clock=time.time):
    if type(older_than) is not int or older_than<1 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool or not callable(clock):raise ValueError("Invalid cleanup policy")
    now=clock()
    if type(now) not in (int,float) or not isfinite(now):raise ValueError("Invalid cleanup clock")
    cutoff=now-older_than
    root=storage.root
    selected=[]
    def eligible(path):
        try:
            relative=path.relative_to(root)
            if not path.name.startswith(".pyweb-upload-") or not relative.parts:return None
            parent=root
            for part in relative.parts[:-1]:
                parent=parent/part
                if parent.is_symlink() or not parent.is_dir():return None
            info=path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_mtime>=cutoff:return None
            return (info.st_dev,info.st_ino,info.st_mtime_ns,info.st_size)
        except (FileNotFoundError,ValueError):return None
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(n for n in dirs if not (Path(parent)/n).is_symlink())
        for name in sorted(files):
            path=Path(parent)/name
            identity=eligible(path)
            if identity is not None:selected.append((path,identity))
            if len(selected)>=limit:break
        if len(selected)>=limit:break
    deleted=0
    if confirmed:
        for path,identity in selected:
            if eligible(path)!=identity:continue
            try:path.unlink();deleted+=1
            except FileNotFoundError:continue
    return {"selected":[p.relative_to(root).as_posix() for p,_ in selected],"deleted":deleted}
