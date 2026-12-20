from urllib.parse import quote
import unicodedata

def content_disposition(filename,*,inline=False):
    if type(inline) is not bool or not isinstance(filename,str) or not 1<=len(filename)<=200 or not filename.strip() or filename in (".","..") or any(c in "/\\" or unicodedata.category(c).startswith("C") for c in filename):raise ValueError("Invalid filename")
    if len(filename.encode("utf-8"))>800:raise ValueError("Filename exceeds byte budget")
    fallback="".join(c if c.isascii() and (c.isalnum() or c in "._-") else "_" for c in filename)
    return ('inline' if inline else 'attachment')+'; filename="'+fallback+'"; filename*=UTF-8\'\''+quote(filename,safe="")
def attachment_disposition(filename):
    return content_disposition(filename)

def validate_filename(filename):
    attachment_disposition(filename)
    return filename

def ascii_filename(filename):
    validate_filename(filename)
    return "".join(c if c.isascii() and (c.isalnum() or c in "._-") else "_" for c in filename)

def encoded_filename(filename):
    return quote(validate_filename(filename),safe="")

def inline_disposition(filename):
    return "inline"+attachment_disposition(filename)[len("attachment"):]

def normalized_filename(filename):
    return validate_filename(unicodedata.normalize("NFC",validate_filename(filename)))

def filename_extension(filename):
    from pathlib import PurePosixPath
    return PurePosixPath(validate_filename(filename)).suffix.lower()

def require_extension(filename,allowed):
    if filename_extension(filename) not in {ext.lower() for ext in allowed}:raise ValueError("Unsupported extension")
    return filename

def download_headers(filename,*,size=None):
    result={"Content-Disposition":attachment_disposition(filename),"X-Content-Type-Options":"nosniff"}
    if size is not None:
        if type(size) is not int or size<0:raise ValueError("Invalid size")
        result["Content-Length"]=str(size)
    return result

def filename_byte_budget(filename,maximum=255):
    if type(maximum) is not int or maximum<1 or len(validate_filename(filename).encode("utf-8"))>maximum:raise ValueError("Filename exceeds byte budget")
    return filename
