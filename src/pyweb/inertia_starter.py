"""Separate React/Inertia v2 starter, leaving existing frontend selections intact."""
from pathlib import Path
import json


def install(root,kind='react'):
    if kind not in ('react','vue','svelte'):raise ValueError('Unsupported Inertia frontend')
    root=Path(root); target=root/'inertia-demo'
    target.mkdir(exist_ok=False)
    files={
        'package.json':json.dumps({'name':'pyweb-inertia','private':True,'type':'module','scripts':{'build':'vite build'},'dependencies':{'@inertiajs/react':'^2.0.0','react':'^19.0.0','react-dom':'^19.0.0'},'devDependencies':{'vite':'^6.0.0','@vitejs/plugin-react':'^4.3.0'}},indent=2),
        'vite.config.js':'''import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({plugins:[react()],base:'/inertia-assets/',build:{outDir:'../public/inertia',emptyOutDir:true,rollupOptions:{input:'src/app.jsx',output:{entryFileNames:'app.js',chunkFileNames:'[name]-[hash].js',assetFileNames:'[name]-[hash][extname]'}}}});
''',
        'src/app.jsx':'''import React from 'react';
import {createRoot} from 'react-dom/client';
import {createInertiaApp,Link,Deferred,router} from '@inertiajs/react';
const pages={
  Welcome:({message,details,extra,items=[],nextPage})=><main>
    <h1>{message}</h1><Link href="/inertia/about">About</Link>
    <Deferred data="details" fallback={<p>Loading details...</p>}><p id="details">{details}</p></Deferred>
    <button type="button" onClick={()=>router.reload({only:['extra']})}>Load optional data</button>
    {extra!==undefined&&<p id="extra">{extra}</p>}
    <ul id="items">{items.map(item=><li key={item.id}>{item.label}</li>)}</ul>
    {nextPage!==null&&<button type="button" onClick={()=>router.get('/inertia',{page:nextPage},{only:['items','nextPage'],preserveState:true,preserveScroll:true})}>Load more</button>}
    <button type="button" onClick={()=>router.get('/inertia',{page:1},{only:['items','nextPage'],reset:['items'],preserveState:true})}>Reset list</button>
  </main>,
  About:()=> <main><h1>About PyWeb</h1><Link href="/inertia">Home</Link></main>
};
createInertiaApp({resolve:name=>{if(!Object.hasOwn(pages,name))throw Error('Unknown page');return pages[name]},setup({el,App,props}){createRoot(el).render(<App {...props}/>);}});
''',
        'README.md':'''# Inertia React integration\nRun `npm install` and `npm run build` here. From the project root run `pyweb serve`. The generated application mounts `/inertia` and `/inertia/about` when the build exists. The demo exercises deferred and optional props, partial navigation, array merging and resetting. For custom projects call `mount_inertia(app)` from `pyweb.inertia_starter`. This is an Inertia v2 protocol subset, not complete v2 or v3 parity.\n'''
    }
    if kind!='react':
        from .inertia_frontends import alternative
        files=alternative(kind)
    from importlib.resources import files as resources
    metadata=resources("pyweb").joinpath("templates","inertia_head","navigation.mjs.tmpl").read_text(encoding="utf-8")
    files["src/page-head.mjs"]=metadata
    entry="src/app.jsx" if kind=="react" else "src/app.js"
    files[entry]='import {applyPageHead} from "./page-head.mjs";\n'+files[entry]
    files[entry]=files[entry].replace("createInertiaApp({", "router.on('navigate',event=>{if(event.detail.page.props.pageHead)applyPageHead(event.detail.page)});\ncreateInertiaApp({")
    if kind=="vue":
        files[entry]=files[entry].replace("{createInertiaApp}", "{createInertiaApp,router}")
    if kind=="svelte":
        files[entry]=files[entry].replace("{createInertiaApp}", "{createInertiaApp,router}")
    for name,contents in files.items():
        p=target/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(contents,encoding='utf-8')
    return target


def mount_inertia(app,root='public/inertia'):
    import hashlib
    from fastapi import Request, Query
    from starlette.staticfiles import StaticFiles
    from .inertia import Inertia, deferred, optional, merge
    p=Path(root)
    if not (p/'app.js').is_file(): return False
    digest=hashlib.sha256()
    for asset in sorted(p.rglob('*')):
        if asset.is_file():
            digest.update(asset.relative_to(p).as_posix().encode()+b'\0')
            digest.update(hashlib.sha256(asset.read_bytes()).digest())
    version=digest.hexdigest()[:20]
    from .inertia_navigation_head import NavigationHead
    from .inertia_head import PageHead
    inertia=NavigationHead('/inertia-assets/app.js',version=version,
        head=lambda request,component:PageHead(title="About PyWeb" if component=="About" else "Welcome to PyWeb",description="PyWeb Inertia demonstration"))
    app.mount('/inertia-assets',StaticFiles(directory=p),name='inertia-assets')
    @app.get('/inertia',include_in_schema=False)
    def home(request:Request,page:int=Query(1,ge=1,le=3)):
        return inertia.render(request,'Welcome',{
            'message':'Welcome to PyWeb Inertia',
            'details':deferred(lambda:'Deferred details loaded','details'),
            'extra':optional(lambda:'Optional data loaded'),
            'items':merge([{'id':i,'label':f'Item {i}'} for i in range((page-1)*2+1,page*2+1)],match='id'),
            'nextPage':page+1 if page<3 else None})
    @app.get('/inertia/about',include_in_schema=False)
    def about(request:Request): return inertia.render(request,'About')
    return True
