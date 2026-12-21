"""Select a registered response representation using Accept and Accept-Language."""
from dataclasses import dataclass
from decimal import Decimal
from itertools import islice
import re
from .http_negotiation import media_quality, language_quality

@dataclass(frozen=True)
class Representation:
    name: str
    media: str
    language: str

def select_representation(available, *, accept="", language="", maximum=64):
    if type(maximum) is not int or not 1 <= maximum <= 256:
        raise ValueError("Invalid representation limit")
    for header in (accept, language):
        if not isinstance(header, str) or len(header) > 4096 or any(ord(c) < 32 or ord(c) > 126 for c in header):
            raise ValueError("Invalid preference header")
        if len(header.split(",")) > 64:
            raise ValueError("Too many preferences")
    rows = list(islice(available, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("Too many representations")
    seen = set()
    best, score = None, Decimal(0)
    for row in rows:
        if not isinstance(row, Representation) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", row.name):
            raise ValueError("Invalid representation")
        if row.name in seen:
            raise ValueError("Duplicate representation")
        seen.add(row.name)
        if not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+", row.media):
            raise ValueError("Invalid media type")
        if not re.fullmatch(r"[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*", row.language):
            raise ValueError("Invalid language tag")
        quality = media_quality(accept, row.media) * language_quality(language, row.language)
        if quality > score:
            best, score = row, quality
    return best

def representation_headers(row):
    if row is None:
        return {"Vary": "Accept, Accept-Language"}
    return {"Content-Type": row.media, "Content-Language": row.language,
            "Vary": "Accept, Accept-Language"}


def representation_inventory(available,*,maximum=64):
    rows=tuple(islice(available,maximum+1)) if type(maximum) is int and 1<=maximum<=256 else ()
    if type(maximum) is not int or not 1<=maximum<=256:raise ValueError('Invalid limit')
    select_representation(rows,maximum=maximum)
    return rows


def representation_catalog(available,*,maximum=64):
    return {v.name:v for v in representation_inventory(available,maximum=maximum)}


def representation_documents(available,*,maximum=64):
    return tuple({'name':v.name,'media':v.media,'language':v.language} for v in representation_inventory(available,maximum=maximum))


def representation_from_documents(documents,*,maximum=64):
    if not isinstance(documents,(tuple,list)) or any(not isinstance(v,dict) or set(v)!={'name','media','language'} for v in documents):raise ValueError('Invalid representations')
    return representation_inventory((Representation(**v) for v in documents),maximum=maximum)


def representation_filter(available,*,media=None,language=None,maximum=64):
    rows=representation_inventory(available,maximum=maximum)
    return tuple(v for v in rows if (media is None or v.media.lower()==media.lower()) and (language is None or v.language.lower()==language.lower()))


def representation_require(available,**preferences):
    from fastapi import HTTPException
    row=select_representation(available,**preferences)
    if row is None:raise HTTPException(406,'No acceptable representation',headers={'Vary':'Accept, Accept-Language'})
    return row


def representation_from_request(request,available,*,maximum=64):
    return representation_require(available,accept=','.join(request.headers.getlist('accept')),language=','.join(request.headers.getlist('accept-language')),maximum=maximum)


def representation_response(row,body,*,status=200,maximum_bytes=1048576):
    from starlette.responses import Response
    representation_inventory([row])
    if not isinstance(body,bytes) or type(maximum_bytes) is not int or not 0<=maximum_bytes<=16777216 or len(body)>maximum_bytes:raise ValueError('Invalid response body')
    return Response(body,status_code=status,headers=representation_headers(row))


def representation_renderers(available,renderers):
    catalog=representation_catalog(available)
    if not isinstance(renderers,dict) or catalog.keys()!=renderers.keys() or any(not callable(v) for v in renderers.values()):raise ValueError('Invalid renderers')
    return {k:(v,renderers[k]) for k,v in catalog.items()}


def render_negotiated(request,available,renderers,data,*,maximum_bytes=1048576):
    from .orm_tools import sync_call
    catalog=representation_renderers(available,renderers);row=representation_from_request(request,[v[0] for v in catalog.values()]);body=sync_call(catalog[row.name][1],data)
    return representation_response(row,body,maximum_bytes=maximum_bytes)
