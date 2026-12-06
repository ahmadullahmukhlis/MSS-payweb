from pathlib import Path

def install(root):
    path=Path(root)/'public'/'pyweb-components.js'
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f:
        f.write('''// Trusted same-origin component templates only. Never interpolate untrusted HTML.\nexport function mountComponent(root,name,tokenProvider,base='/api/components'){\n  if(!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name))throw Error('Invalid component name');\n  async function request(action,data){\n    const token=await tokenProvider(); if(!token)throw Error('Authentication required');\n    const headers={Authorization:'Bearer '+token};\n    const opts={headers,credentials:'same-origin',cache:'no-store'};\n    if(action){headers['Content-Type']='application/json';opts.method='POST';opts.body=JSON.stringify({action,data});}\n    const response=await fetch(base+'/'+encodeURIComponent(name),opts);\n    if(!response.ok)throw Error('Component request failed: '+response.status);\n    const result=await response.json(); const template=document.createElement('template');template.innerHTML=result.html;\n    root.replaceChildren(template.content);\n  }\n  return {refresh:()=>request(),action:(name,data={})=>request(name,data)};\n}\n''')
    return path
