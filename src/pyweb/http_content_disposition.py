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
