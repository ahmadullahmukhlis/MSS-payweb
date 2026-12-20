from decimal import Decimal
import re

def media_preferences(header):
    """Rank explicit media ranges by quality, retaining original tie order."""
    if not isinstance(header,str) or len(header)>8192:
        raise ValueError("Invalid Accept header")
    rows=[]
    for part in header.split(","):
        pieces=part.strip().split(";")
        media=pieces[0].strip().lower()
        if not re.fullmatch(r"[a-z0-9!#$&^_.+*-]+/[a-z0-9!#$&^_.+*-]+",media):
            raise ValueError("Invalid media range")
        quality=Decimal(1)
        seen=False
        for param in pieces[1:]:
            key,sep,value=param.strip().partition("=")
            if key.lower()=="q":
                if seen or not sep or not re.fullmatch(r"(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)",value):
                    raise ValueError("Invalid quality")
                quality=Decimal(value)
                seen=True
        if quality:
            rows.append((media,quality))
    return tuple(media for media,_ in sorted(rows,key=lambda row:row[1],reverse=True))
