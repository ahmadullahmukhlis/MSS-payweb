from urllib.parse import quote
import unicodedata

def attachment_header(filename):
    if not isinstance(filename,str) or not filename or len(filename)>255 or any(unicodedata.category(c).startswith("C") or c in "/\\" for c in filename) or filename in (".",".."):
        raise ValueError("Invalid filename")
    fallback=unicodedata.normalize("NFKD",filename).encode("ascii","ignore").decode()
    fallback="".join(c if c.isalnum() or c in "._- " else "_" for c in fallback).strip() or "download"
    if fallback in (".",".."): fallback="download"
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename,safe='')}"


def inline_header(filename):
    return attachment_header(filename).replace('attachment;','inline;',1)


def download_filename(filename):
    attachment_header(filename)
    return filename


def filename_with_extension(name,extension):
    import re
    if not isinstance(extension,str) or not re.fullmatch(r'[A-Za-z0-9]{1,16}',extension): raise ValueError('Invalid extension')
    return download_filename(download_filename(name)+'.'+extension.lower())


def filename_fallback(filename):
    return attachment_header(filename).split('filename="',1)[1].split('"',1)[0]


def filename_utf8_parameter(filename):
    return attachment_header(filename).split('filename*=',1)[1]


def disposition_headers(filename,*,inline=False):
    if type(inline) is not bool: raise ValueError('Invalid disposition')
    return {'Content-Disposition':inline_header(filename) if inline else attachment_header(filename),'X-Content-Type-Options':'nosniff'}


def apply_disposition(response,filename,*,inline=False):
    for name,value in disposition_headers(filename,inline=inline).items(): response.headers[name]=value
    return response


def filename_from_mime(stem,media_type):
    extensions={'application/pdf':'pdf','application/json':'json','text/plain':'txt','text/csv':'csv','image/png':'png','image/jpeg':'jpg'}
    if media_type not in extensions: raise ValueError('Unknown media type')
    return filename_with_extension(stem,extensions[media_type])


def filename_byte_budget(filename,*,maximum=255):
    if type(maximum) is not int or not 1<=maximum<=1024: raise ValueError('Invalid filename budget')
    if len(download_filename(filename).encode())>maximum: raise ValueError('Filename too long')
    return filename


def download_response(data,filename,*,media_type='application/octet-stream',maximum=10485760):
    from starlette.responses import Response
    if not isinstance(data,bytes) or type(maximum) is not int or maximum<0 or len(data)>maximum: raise ValueError('Invalid download budget')
    return Response(data,media_type=media_type,headers=disposition_headers(filename))

def parse_disposition(value):
    import re
    from urllib.parse import unquote_to_bytes
    if not isinstance(value,str) or len(value)>4096 or any(ord(c)<32 or ord(c)>126 for c in value): raise ValueError('Invalid disposition')
    match=re.fullmatch(r'(attachment|inline); filename="([A-Za-z0-9._ -]+)"; filename\*=UTF-8\x27\x27([A-Za-z0-9_.~%\-]+)',value)
    if not match: raise ValueError('Unsupported disposition format')
    kind,fallback,encoded=match.groups()
    if re.search(r'%(?![a-fA-F0-9]{2})',encoded): raise ValueError('Invalid percent encoding')
    try: filename=unquote_to_bytes(encoded).decode('utf-8')
    except UnicodeError: raise ValueError('Invalid filename encoding') from None
    download_filename(filename)
    if fallback!=filename_fallback(filename): raise ValueError('Inconsistent filename fallback')
    return {'kind':kind,'filename':filename,'fallback':fallback}

def disposition_filename(value):
    return parse_disposition(value)['filename']

def disposition_kind(value):
    return parse_disposition(value)['kind']

def require_attachment(value):
    row=parse_disposition(value)
    if row['kind']!='attachment': raise ValueError('Attachment required')
    return row['filename']

def filename_extension(filename):
    from pathlib import PurePosixPath
    return PurePosixPath(download_filename(filename)).suffix.lower().lstrip('.')

def filename_require_extension(filename,extensions):
    import re
    if not isinstance(extensions,(list,tuple)) or not 1<=len(extensions)<=100 or any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9]{1,16}',v) for v in extensions): raise ValueError('Invalid extension policy')
    if filename_extension(filename) not in {v.lower() for v in extensions}: raise ValueError('Extension denied')
    return filename

def filename_normalized(filename,*,maximum=255):
    return filename_byte_budget(unicodedata.normalize('NFC',download_filename(filename)),maximum=maximum)

def disposition_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected headers')
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError('Ambiguous disposition')
    return parse_disposition(rows[0]) if rows else None

def disposition_require_filename(value,expected):
    row=parse_disposition(value)
    if row['filename']!=download_filename(expected): raise ValueError('Unexpected filename')
    return row

def safe_attachment_response(data,filename,*,extensions,media_type='application/octet-stream',maximum=10485760):
    filename_require_extension(filename,extensions);filename_byte_budget(filename)
    response=download_response(data,filename,media_type=media_type,maximum=maximum);response.headers['Cache-Control']='no-store'
    return response
