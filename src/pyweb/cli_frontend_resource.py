"""Generate an explicit resource mount module for every shared UI starter."""
import json
import re

def frontend_resource_plan(name, slug):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,99}",name):
        raise ValueError("Invalid frontend resource identifier")
    if not isinstance(slug,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,127}",slug):
        raise ValueError("Invalid frontend resource slug")
    path=json.dumps("/api/"+slug)
    title=json.dumps(name)
    source="""// Generated resource: authorization and tenant scope remain server-owned.
import '/components/resource-page.js';
export const resource = Object.freeze({path: PATH, title: TITLE, navigation: Object.freeze({slug: SLUG, label: TITLE})});
export function mountResource(host, {getToken, density='xs', path=resource.path}={}){
 if(!(host instanceof HTMLElement))throw TypeError('Expected resource host');
 if(typeof getToken!=='function')throw TypeError('Provide the authenticated token callback');
 if(!['xs','sm'].includes(density))throw TypeError('Invalid density');
 const element=document.createElement('mss-resource-page');
 element.dataset.density=density;
 element.configure({path,getToken});
 host.append(element);
 return {element,dispose(){element.remove();}};
}
"""
    replacements={"PATH":path,"TITLE":title,"SLUG":json.dumps(slug)}
    source=re.sub(r"\b(?:PATH|TITLE|SLUG)\b",lambda match:replacements[match.group()],source)
    return {"frontend/public/resources/"+slug+".js":source}
