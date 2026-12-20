from urllib.parse import quote
import unicodedata

def attachment_header(filename):
    if not isinstance(filename,str) or not filename or len(filename)>255 or any(unicodedata.category(c).startswith("C") or c in "/\\" for c in filename) or filename in (".",".."):
        raise ValueError("Invalid filename")
    fallback=unicodedata.normalize("NFKD",filename).encode("ascii","ignore").decode()
    fallback="".join(c if c.isalnum() or c in "._- " else "_" for c in fallback).strip() or "download"
    if fallback in (".",".."): fallback="download"
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename,safe='')}"
