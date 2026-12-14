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
