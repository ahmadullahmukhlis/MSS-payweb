from html import escape
from urllib.parse import quote
import re
from base64 import b64decode
from binascii import Error as Base64Error

def _url(value):
    if not isinstance(value,str) or not 1<=len(value)<=8192 or not value.startswith("/") or value.startswith("//") or any(ord(c)<33 or ord(c)>126 for c in value) or any(c in value for c in "\\?#<>"):
        raise ValueError("Invalid asset URL")
    return value

def _nonce(value):
    if value is None:return None
    if not isinstance(value,str) or not 1<=len(value)<=256 or not re.fullmatch(r"[A-Za-z0-9+/_-]+={0,2}",value):
        raise ValueError("Invalid CSP nonce")
    return value

def _integrity(value):
    if not isinstance(value,str) or len(value)>256:raise ValueError("Invalid integrity metadata")
    match=re.fullmatch(r"(sha256|sha384|sha512)-([A-Za-z0-9+/]+={0,2})",value)
    if match is None:raise ValueError("Invalid integrity metadata")
    try:raw=b64decode(match[2],validate=True)
    except (ValueError,Base64Error):raise ValueError("Invalid integrity metadata") from None
    if len(raw)!={"sha256":32,"sha384":48,"sha512":64}[match[1]]:raise ValueError("Invalid integrity digest")
    return value

def _integrity_attr(value):
    return "" if value is None else ' integrity="'+escape(_integrity(value),quote=True)+'" crossorigin="anonymous"'
from .frontend_asset_manifest_validation import validate_manifest,static_dependencies

def asset_url(base,path):
    if not isinstance(base,str) or not base.startswith("/") or base.startswith("//") or any(c in base for c in "\\?#\r\n<>"):
        raise ValueError("Invalid asset base")
    if not re.fullmatch(r"/(?:[A-Za-z0-9._~-]+/)*[A-Za-z0-9._~-]*",base) or any(segment in (".","..") for segment in base.split("/")):
        raise ValueError("Invalid asset base")
    if not isinstance(path,str) or not path or path.startswith("/") or any(c in path for c in "\\?#:\r\n") or any(x in (".","..","") for x in path.split("/")):
        raise ValueError("Invalid asset path")
    if len(base)>2048 or len(path)>4096 or any(not c.isprintable() for c in path):raise ValueError("Invalid asset path")
    try:return _url(base.rstrip("/")+"/"+quote(path,safe="/-._~"))
    except UnicodeError:raise ValueError("Invalid asset encoding") from None

def static_files(manifest,entry):
    validate_manifest(manifest,[entry])
    return tuple(dict.fromkeys(manifest[n]["file"] for n in static_dependencies(manifest,entry)))

def css_files(manifest,entry):
    validate_manifest(manifest,[entry])
    return tuple(dict.fromkeys(p for n in (entry,*static_dependencies(manifest,entry)) for p in manifest[n].get("css",[])))

def script_tag(url,nonce=None,*,integrity=None):
    nonce=_nonce(nonce)
    attr="" if nonce is None else ' nonce="'+escape(nonce,quote=True)+'"'
    return '<script type="module" src="'+escape(_url(url),quote=True)+'"'+attr+_integrity_attr(integrity)+'></script>'

def stylesheet_tag(url,*,integrity=None):
    return '<link rel="stylesheet" href="'+escape(_url(url),quote=True)+'"'+_integrity_attr(integrity)+'>'

def modulepreload_tag(url,*,integrity=None):
    return '<link rel="modulepreload" href="'+escape(_url(url),quote=True)+'"'+_integrity_attr(integrity)+'>'

def entry_tags(manifest,entry,*,base="/build",nonce=None,integrity=None,require_integrity=False):
    validate_manifest(manifest,[entry]);_nonce(nonce)
    if type(require_integrity) is not bool:raise ValueError("Invalid integrity policy")
    integrity={} if integrity is None else integrity
    if not isinstance(integrity,dict) or len(integrity)>10000:raise ValueError("Invalid integrity inventory")
    css=css_files(manifest,entry);scripts=static_files(manifest,entry);main=manifest[entry]["file"]
    scripts=tuple(p for p in scripts if p!=main)
    selected=(*css,*scripts,main)
    if require_integrity and any(p not in integrity for p in selected):raise ValueError("Missing asset integrity")
    for p in selected:
        if p in integrity:_integrity(integrity[p])
    return tuple([*(stylesheet_tag(asset_url(base,p),integrity=integrity.get(p)) for p in css),
                  *(modulepreload_tag(asset_url(base,p),integrity=integrity.get(p)) for p in scripts),
                  script_tag(asset_url(base,main),nonce,integrity=integrity.get(main))])

def link_header(manifest,entry,*,base="/build",maximum=8192):
    if type(maximum) is not int or not 1<=maximum<=65536:raise ValueError("Invalid header budget")
    css=css_files(manifest,entry);scripts=static_files(manifest,entry)
    main=manifest[entry]["file"]
    rows=[*(f"<{asset_url(base,p)}>; rel=preload; as=style" for p in css),*(f"<{asset_url(base,p)}>; rel=modulepreload" for p in scripts if p!=main)]
    value=", ".join(rows)
    if len(value.encode("ascii"))>maximum: raise ValueError("Link header exceeds budget")
    return value

def apply_preload(response,manifest,entry,**options):
    value=link_header(manifest,entry,**options)
    if value: response.headers.append("Link",value)
    return response

def render_entry(manifest,entry,**options):
    return "\n".join(entry_tags(manifest,entry,**options))
