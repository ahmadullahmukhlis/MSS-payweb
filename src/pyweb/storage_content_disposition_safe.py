from urllib.parse import quote
import unicodedata

def content_disposition(filename,*,inline=False):
    if type(inline) is not bool or not isinstance(filename,str) or not 1<=len(filename)<=200 or not filename.strip() or filename in (".","..") or any(c in "/\\" or unicodedata.category(c).startswith("C") for c in filename):raise ValueError("Invalid filename")
    if len(filename.encode("utf-8"))>800:raise ValueError("Filename exceeds byte budget")
    fallback="".join(c if c.isascii() and (c.isalnum() or c in "._-") else "_" for c in filename)
    return ('inline' if inline else 'attachment')+'; filename="'+fallback+'"; filename*=UTF-8\'\''+quote(filename,safe="")
def attachment_disposition(filename):
    return content_disposition(filename)
