"""Separate React/Inertia starter, leaving the existing frontend selection intact."""
from pathlib import Path
import json

def install(root):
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
import {createInertiaApp,Link} from '@inertiajs/react';
const pages={Welcome:({message})=><main><h1>{message}</h1><Link href="/inertia/about">About</Link></main>,About:()=> <main><h1>About PyWeb</h1><Link href="/inertia">Home</Link></main>};
createInertiaApp({resolve:name=>{if(!pages[name])throw Error('Unknown page');return pages[name]},setup({el,App,props}){createRoot(el).render(<App {...props}/>);}});
''',
        'README.md':'''# Inertia React integration\nRun `npm install` and `npm run build` here. From the project root run `pyweb serve`. The generated application mounts `/inertia` and `/inertia/about` when the build exists. For custom projects call `mount_inertia(app)` from `pyweb.inertia_starter`. The integration is an alpha protocol subset.\n'''
    }
    for name,contents in files.items():
        p=target/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(contents)
    return target

def mount_inertia(app,root='public/inertia'):
    import hashlib
    from fastapi import Request
    from starlette.staticfiles import StaticFiles
    from .inertia import Inertia
    p=Path(root)
    if not (p/'app.js').is_file(): return False
    version=hashlib.sha256((p/'app.js').read_bytes()).hexdigest()[:20]
    inertia=Inertia('/inertia-assets/app.js',version=version)
    app.mount('/inertia-assets',StaticFiles(directory=p),name='inertia-assets')
    @app.get('/inertia',include_in_schema=False)
    def home(request:Request): return inertia.render(request,'Welcome',{'message':'Welcome to PyWeb Inertia'})
    @app.get('/inertia/about',include_in_schema=False)
    def about(request:Request): return inertia.render(request,'About')
    return True
