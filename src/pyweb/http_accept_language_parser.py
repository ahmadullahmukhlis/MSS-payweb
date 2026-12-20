import re

def language_preferences(header: str):
    if not isinstance(header,str) or len(header)>8192:
        raise ValueError("Invalid language header")
    items=[]
    for index, item in enumerate(header.split(",")):
        item=item.strip()
        if not item: continue
        match=re.fullmatch(r"([A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*|\*)(?:\s*;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?",item)
        if not match: raise ValueError("Invalid language preference")
        tag,quality=match.groups()
        q=float(quality) if quality is not None else 1.0
        items.append((tag.lower(),q,index))
    return tuple((tag,q) for tag,q,index in sorted(items,key=lambda row:(-row[1],row[2])) if q>0)
