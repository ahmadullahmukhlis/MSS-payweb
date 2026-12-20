"""Verify the generated Echo browser client against the installed core resource."""
import hashlib,hmac
from pathlib import Path
from importlib.resources import files

def client_digest():
    raw=files("pyweb").joinpath("templates","echo","echo.mjs.tmpl").read_text(encoding="utf-8").encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def verify_client(directory,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid asset budget")
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise ValueError("Asset directory required")
    path=root/"echo.mjs"
    if path.is_symlink():raise ValueError("Unexpected asset symlink")
    if not path.is_file():raise FileNotFoundError(path)
    with path.open("rb") as stream:raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes:raise ValueError("Asset byte budget exceeded")
    digest=hashlib.sha256(raw).hexdigest()
    if not hmac.compare_digest(digest,client_digest()):raise ValueError("Echo client integrity mismatch")
    return {"sha256":digest,"bytes":len(raw)}
