from pathlib import Path
def prepare_project_directory(parent,name):
    if not isinstance(name,str) or not name.isascii() or not name or len(name)>100 or not name[0].isalpha() or any(not(c.isalnum() or c in "_-") for c in name):raise ValueError("Invalid project name")
    root=Path(parent).resolve(strict=True)
    if not root.is_dir():raise ValueError("Project parent must be a directory")
    target=root/name
    target.mkdir(mode=0o700,exist_ok=False)
    return target
