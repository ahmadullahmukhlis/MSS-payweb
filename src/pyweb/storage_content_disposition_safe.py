from urllib.parse import quote
import unicodedata

def attachment_disposition(filename):
    if not isinstance(filename,str) or not 1<=len(filename)<=200 or filename in (".","..") or any(c in "/\\" or unicodedata.category(c).startswith("C") for c in filename):raise ValueError("Invalid filename")
    fallback="".join(c if c.isascii() and (c.isalnum() or c in "._-") else "_" for c in filename)
    return 'attachment; filename="'+fallback+'"; filename*=UTF-8\'\''+quote(filename,safe="")
