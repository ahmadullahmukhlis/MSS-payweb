import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const source=await readFile(new URL('../../src/pyweb/templates/application/public/pyweb-precognition.mjs.tmpl',import.meta.url),'utf8');
const {liveValidator}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
globalThis.location={origin:'https://example.test'};
const json=(value,headers={})=>new Response(JSON.stringify(value),{status:422,headers:{'Content-Type':'application/json',...headers}});
const client=options=>liveValidator('/preview',{debounceMs:0,...options});

test('bounded JSON validation response',async()=>{
  globalThis.fetch=async()=>json({errors:{name:['Required']}});
  assert.equal((await client().validate({name:''},['name'])).errors.name[0],'Required');
});
test('declared response budget',async()=>{
  globalThis.fetch=async()=>json({errors:{name:['Required']}},{'Content-Length':'999'});
  await assert.rejects(client({maxResponseBytes:100}).validate({},['name']),/too large/);
});
test('stream response budget',async()=>{
  globalThis.fetch=async()=>new Response(new ReadableStream({start(c){c.enqueue(new Uint8Array(100));c.close();}}),{status:422,headers:{'Content-Type':'application/json'}});
  await assert.rejects(client({maxResponseBytes:10}).validate({},['name']),/too large/);
});
test('invalid media type',async()=>{
  globalThis.fetch=async()=>new Response('{}',{status:422,headers:{'Content-Type':'text/plain'}});
  await assert.rejects(client().validate({},['name']),/Invalid validation response/);
});
test('invalid UTF8',async()=>{
  globalThis.fetch=async()=>new Response(new Uint8Array([255]),{status:422,headers:{'Content-Type':'application/json'}});
  await assert.rejects(client().validate({},['name']));
});
test('error count limit',async()=>{
  globalThis.fetch=async()=>json({errors:{name:['one','two']}});
  await assert.rejects(client({maxErrors:1}).validate({},['name']),/Too many/);
});
test('credential deadline',async()=>{
  globalThis.fetch=async()=>assert.fail('unexpected network');
  await assert.rejects(client({timeoutMs:10,tokenProvider:()=>new Promise(()=>{})}).validate({},['name']),/deadline/);
});
test('fetch deadline',async()=>{
  globalThis.fetch=async()=>new Promise(()=>{});
  await assert.rejects(client({timeoutMs:10}).validate({},['name']),/deadline/);
});
test('cancel pending credential provider',async()=>{
  const v=client({tokenProvider:()=>new Promise(()=>{})});
  const pending=v.validate({},['name']);
  v.cancel();
  assert.deepEqual(await pending,{stale:true});
});
test('invalid policy',()=>{
  assert.throws(()=>client({maxResponseBytes:0}));
  assert.throws(()=>client({maxErrors:0}));
  assert.throws(()=>client({timeoutMs:0}));
});
