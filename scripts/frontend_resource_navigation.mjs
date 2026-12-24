// Execute against the generated frontend/public tree using Node's module mode.
import assert from 'node:assert/strict';
const base=process.argv[2];if(!base)throw Error('Pass frontend/public file URL');
const {resourceEntries}=await import(new URL('core/resource-registry.js',base));
const {guardRoute}=await import(new URL('core/guards/auth-guard.js',base));
const [product]=resourceEntries([{slug:'products',label:'Products'}]);
assert.equal(product.key,'resource-products');
assert.equal(guardRoute(product.key,{authenticated:false,resourceKeys:[product.key]}),'login');
assert.equal(guardRoute(product.key,{authenticated:true,resourceKeys:[product.key]}),product.key);
assert.equal(guardRoute('resource-private',{authenticated:true,resourceKeys:[product.key]}),'dashboard');
assert.throws(()=>resourceEntries([{slug:'../bad',label:'Bad'}]));
assert.throws(()=>resourceEntries([{slug:'products',label:'Products'},{slug:'products',label:'Duplicate'}]));
console.log('Resource navigation contracts passed');
