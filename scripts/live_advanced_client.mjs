import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const source=await readFile(new URL('../src/pyweb/templates/application/public/pyweb-live.mjs.tmpl',import.meta.url));
const {morphChildren,urlPatch}=await import('data:text/javascript;base64,'+source.toString('base64'));

class Element {
  constructor(tag,attrs={},children=[]){this.nodeType=1;this.tagName=tag;this.namespaceURI='html';this.attrs=attrs;this.childNodes=children;}
  get attributes(){return Object.entries(this.attrs).map(([name,value])=>({name,value}));}
  getAttribute(name){return this.attrs[name]??null;}
  hasAttribute(name){return Object.hasOwn(this.attrs,name);}
  setAttribute(name,value){this.attrs[name]=value;}
  removeAttribute(name){delete this.attrs[name];}
  replaceChildren(...children){this.childNodes=children;}
}
const keyed=(tag,key,attrs={},children=[])=>new Element(tag,{'data-pyweb-key':key,...attrs},children);

test('keyed siblings preserve identity but reconcile attributes and children',()=>{
  const child=keyed('SPAN','label',{class:'old'},[{nodeType:3,textContent:'old'}]);
  const root=new Element('DIV',{},[child,keyed('P','gone')]);
  const text={nodeType:3,textContent:'new'};
  const fresh=new Element('DIV',{},[keyed('P','new'),keyed('SPAN','label',{title:'new'},[text])]);
  morphChildren(root,fresh);
  assert.equal(root.childNodes[1],child);assert.deepEqual(child.attrs,{'data-pyweb-key':'label',title:'new'});assert.equal(child.childNodes[0],text);
});
test('duplicate or different-tag keys never reuse old nodes',()=>{
  const one=keyed('P','same'),two=keyed('P','same'),root=new Element('DIV',{},[one,two]);
  const fresh=keyed('P','same');morphChildren(root,new Element('DIV',{},[fresh]));assert.equal(root.childNodes[0],fresh);
  const different=keyed('DIV','same');morphChildren(root,new Element('DIV',{},[different]));assert.equal(root.childNodes[0],different);
});
test('URL state accepts only declared scalar fields and rejects duplicates',()=>{
  const url=new URL('https://example.test/?counter.label=%22hello%22&counter.count=2&counter.private=%22secret%22');
  assert.deepEqual({...urlPatch(url,'counter',['label','count'])},{label:'hello',count:2});
  url.searchParams.append('counter.count','3');assert.throws(()=>urlPatch(url,'counter',['count']));
  url.searchParams.set('counter.count','{}');assert.throws(()=>urlPatch(url,'counter',['count']));
});
