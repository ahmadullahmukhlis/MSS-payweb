from pathlib import PurePosixPath
def validate_manifest(manifest,entries):
    if not isinstance(manifest,dict):raise TypeError("Manifest required")
    def asset(path):
        if not isinstance(path,str) or not path or any(c in path for c in "\\?#:") or path.startswith("/") or ".." in PurePosixPath(path).parts:raise ValueError("Invalid asset path")
        return path
    visited=set()
    def visit(name):
        if name in visited:return
        row=manifest.get(name)
        if not isinstance(row,dict):raise ValueError("Missing manifest entry: "+name)
        visited.add(name)
        asset(row.get("file"))
        for field in ("css","assets"):
            for path in row.get(field,[]):asset(path)
        for field in ("imports","dynamicImports"):
            for imported in row.get(field,[]):visit(imported)
    for entry in entries:visit(entry)
    return sorted(visited)
