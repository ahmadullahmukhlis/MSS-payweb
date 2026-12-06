"""Inertia response adapter; supports navigation and partial property reloads."""
from fastapi.encoders import jsonable_encoder
from starlette.responses import JSONResponse, HTMLResponse, Response
from jinja2 import Environment, select_autoescape
import json

class Inertia:
    def __init__(self,asset_url='/assets/app.js',version='1'):
        self.asset_url=asset_url; self.version=version; self.env=Environment(autoescape=select_autoescape(default=True))
        self.template=self.env.from_string('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><script type="module" src="{{ asset }}"></script></head><body><div id="app" data-page="{{ page }}"></div></body></html>')
    def render(self,request,component,props=None):
        url=request.url.path+('?' + request.url.query if request.url.query else '')
        page={'component':component,'props':jsonable_encoder(props or {}),'url':url,'version':self.version,'clearHistory':False,'encryptHistory':False}
        headers={'Vary':'X-Inertia','Cache-Control':'no-store'}
        if request.headers.get('X-Inertia')=='true':
            if request.method=='GET' and request.headers.get('X-Inertia-Version') not in (None,self.version):
                return Response(status_code=409,headers={**headers,'X-Inertia-Location':url})
            if request.headers.get('X-Inertia-Partial-Component')==component:
                only=request.headers.get('X-Inertia-Partial-Data')
                except_keys=set(request.headers.get('X-Inertia-Partial-Except','').split(','))
                if only: page['props']={k:v for k,v in page['props'].items() if k in only.split(',')}
                page['props']={k:v for k,v in page['props'].items() if k not in except_keys}
            return JSONResponse(page,headers={**headers,'X-Inertia':'true'})
        return HTMLResponse(self.template.render(asset=self.asset_url,page=json.dumps(page)),headers=headers)
