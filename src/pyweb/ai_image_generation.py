"""Opt-in compatible image generation returning bounded PNG bytes."""
import base64,binascii,json,re,struct
from .ai import OpenAICompatible
def generate_png(provider,prompt,*,model,size="1024x1024",max_bytes=8388608):
    if not isinstance(provider,OpenAICompatible):raise TypeError("Compatible provider required")
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt.encode())>16000 or not isinstance(model,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",model):raise ValueError("Invalid image request")
    if size not in ("1024x1024","1024x1536","1536x1024") or type(max_bytes) is not int or not 1<=max_bytes<=16*1024*1024:raise ValueError("Invalid image budget")
    limit=4*((max_bytes+2)//3)+65536
    headers={"Authorization":"Bearer "+provider.key,"Accept-Encoding":"identity"}
    with provider.client.stream("POST",provider.base+"/images/generations",headers=headers,follow_redirects=False,json={"model":model,"prompt":prompt,"size":size,"n":1,"output_format":"png"}) as response:
        response.raise_for_status()
        if response.headers.get("content-type","").split(";",1)[0].lower().strip()!="application/json" or response.headers.get("content-encoding","identity").lower()!="identity":raise ValueError("Unexpected image response")
        raw=bytearray()
        for chunk in response.iter_raw():
            if len(raw)+len(chunk)>limit:raise ValueError("Image response too large")
            raw.extend(chunk)
    row=json.loads(raw);data=row.get("data") if isinstance(row,dict) else None
    if not isinstance(data,list) or len(data)!=1 or not isinstance(data[0],dict):raise ValueError("Invalid image result")
    encoded=data[0].get("b64_json")
    if not isinstance(encoded,str) or len(encoded)>4*((max_bytes+2)//3):raise ValueError("Invalid image encoding")
    try:png=base64.b64decode(encoded,validate=True)
    except (ValueError,binascii.Error):raise ValueError("Invalid image encoding") from None
    if not 33<=len(png)<=max_bytes or png[:8]!=b"\x89PNG\r\n\x1a\n" or png[8:16]!=b"\x00\x00\x00\rIHDR":raise ValueError("Invalid PNG header")
    if struct.unpack(">II",png[16:24])!=tuple(map(int,size.split("x"))):raise ValueError("Unexpected image dimensions")
    return png

def png_chunks(png,*,maximum=16777216,max_chunks=1000):
    import zlib
    if type(maximum) is not int or not 1<=maximum<=16777216 or type(max_chunks) is not int or not 1<=max_chunks<=10000 or not isinstance(png,bytes) or not 33<=len(png)<=maximum or png[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Invalid PNG')
    rows=[];offset=8
    while offset<len(png):
        if len(rows)>=max_chunks or offset+12>len(png):raise ValueError('Invalid PNG chunk budget')
        length,kind=struct.unpack_from('>I4s',png,offset);end=offset+12+length
        if end>len(png) or not re.fullmatch(b'[A-Za-z]{4}',kind):raise ValueError('Invalid PNG chunk')
        data=png[offset+8:end-4]
        if zlib.crc32(kind+data)&0xffffffff!=struct.unpack_from('>I',png,end-4)[0]:raise ValueError('PNG CRC mismatch')
        rows.append((kind,data));offset=end
        if kind==b'IEND':
            if length or offset!=len(png):raise ValueError('Invalid PNG ending')
            break
    if rows[0][0]!=b'IHDR' or rows[-1][0]!=b'IEND' or sum(k==b'IHDR' for k,_ in rows)!=1 or not any(k==b'IDAT' for k,_ in rows):raise ValueError('Invalid PNG structure')
    return tuple(rows)

def png_dimensions(png,**options):
    header=png_chunks(png,**options)[0][1]
    if len(header)!=13:raise ValueError('Invalid PNG header')
    w,h,depth,color,compression,filtering,interlace=struct.unpack('>IIBBBBB',header)
    if not 1<=w<=32768 or not 1<=h<=32768 or w*h>67108864 or depth not in {0:(1,2,4,8,16),2:(8,16),3:(1,2,4,8),4:(8,16),6:(8,16)}.get(color,()) or compression or filtering or interlace not in (0,1):raise ValueError('Invalid PNG image parameters')
    return w,h

def png_require_size(png,width,height,**options):
    if type(width) is not int or type(height) is not int or png_dimensions(png,**options)!=(width,height):raise ValueError('Unexpected image dimensions')
    return png

def png_digest(png,**options):
    import hashlib
    png_dimensions(png,**options)
    return hashlib.sha256(png).hexdigest()

def png_verify(png,expected,**options):
    import hmac
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected):raise ValueError('Invalid image digest')
    return hmac.compare_digest(png_digest(png,**options),expected)

def png_inventory(png,**options):
    from collections import Counter
    return dict(Counter(k.decode('ascii') for k,_ in png_chunks(png,**options)))

def png_report(png,**options):
    w,h=png_dimensions(png,**options)
    return {'width':w,'height':h,'bytes':len(png),'sha256':png_digest(png,**options),'chunks':png_inventory(png,**options)}

def png_response(png,*,filename=None,maximum=16777216):
    from starlette.responses import Response
    png_dimensions(png,maximum=maximum);headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
    if filename is not None:
        if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}\.png',filename):raise ValueError('Invalid filename')
        headers['Content-Disposition']=f'attachment; filename="{filename}"'
    return Response(png,media_type='image/png',headers=headers)

def generate_verified_png(provider,prompt,*,model,size='1024x1024',max_bytes=8388608):
    data=generate_png(provider,prompt,model=model,size=size,max_bytes=max_bytes)
    return png_require_size(data,*map(int,size.split('x')),maximum=max_bytes)

def generate_png_response(provider,prompt,*,model,size='1024x1024',max_bytes=8388608,filename=None):
    return png_response(generate_verified_png(provider,prompt,model=model,size=size,max_bytes=max_bytes),filename=filename,maximum=max_bytes)
