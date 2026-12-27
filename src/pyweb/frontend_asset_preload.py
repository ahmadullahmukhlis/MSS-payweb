from html import escape
from urllib.parse import quote
import re
from .frontend_asset_manifest_validation import validate_manifest,static_dependencies

def asset_url(base,path):
    if not isinstance(base,str) or not base.startswith("/") or base.startswith("//") or any(c in base for c in "\\?#\r\n<>"):
        raise ValueError("Invalid asset base")
    if not re.fullmatch(r"/(?:[A-Za-z0-9._~-]+/)*[A-Za-z0-9._~-]*",base) or any(segment in (".","..") for segment in base.split("/")):
        raise ValueError("Invalid asset base")
    if not isinstance(path,str) or not path or path.startswith("/") or any(c in path for c in "\\?#:\r\n") or any(x in (".","..","") for x in path.split("/")):
        raise ValueError("Invalid asset path")
    return base.rstrip("/")+"/"+quote(path,safe="/-._~")

def static_files(manifest,entry):
    validate_manifest(manifest,[entry])
    return tuple(dict.fromkeys(manifest[n]["file"] for n in static_dependencies(manifest,entry)))

def css_files(manifest,entry):
    validate_manifest(manifest,[entry])
    return tuple(dict.fromkeys(p for n in (entry,*static_dependencies(manifest,entry)) for p in manifest[n].get("css",[])))

def script_tag(url,nonce=None):
    attr="" if nonce is None else ' nonce="'+escape(nonce,quote=True)+'"'
    return '<script type="module" src="'+escape(url,quote=True)+'"'+attr+'></script>'

def stylesheet_tag(url):
    return '<link rel="stylesheet" href="'+escape(url,quote=True)+'">'

def modulepreload_tag(url):
    return '<link rel="modulepreload" href="'+escape(url,quote=True)+'">'

def entry_tags(manifest,entry,*,base="/build",nonce=None):
    validate_manifest(manifest,[entry])
    return tuple([*(stylesheet_tag(asset_url(base,p)) for p in css_files(manifest,entry)),*(modulepreload_tag(asset_url(base,p)) for p in static_files(manifest,entry)),script_tag(asset_url(base,manifest[entry]["file"]),nonce)])

def link_header(manifest,entry,*,base="/build",maximum=8192):
    if type(maximum) is not int or maximum<1: raise ValueError("Invalid header budget")
    rows=[*(f"<{asset_url(base,p)}>; rel=preload; as=style" for p in css_files(manifest,entry)),*(f"<{asset_url(base,p)}>; rel=modulepreload" for p in static_files(manifest,entry))]
    value=", ".join(rows)
    if len(value.encode("ascii"))>maximum: raise ValueError("Link header exceeds budget")
    return value

def apply_preload(response,manifest,entry,**options):
    value=link_header(manifest,entry,**options)
    if value: response.headers.append("Link",value)
    return response

def render_entry(manifest,entry,**options):
    return "\n".join(entry_tags(manifest,entry,**options))
