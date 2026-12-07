import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const source=await readFile(new URL('../../src/pyweb/templates/application/public/pyweb-precognition.mjs.tmpl',import.meta.url),'utf8');
const {liveValidator}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
globalThis.location={origin:'https://app.example'};

test('success and field errors',async()=>{
  const calls=[];
  globalThis.fetch=async(url,options)=>{
    calls.push({url,options});
    if(calls.length===1)return new Response(null,{status:204,headers:{'Precognition-Success':'true'}});
    return Response.json({errors:{email:['Invalid email.']}},{status:422});
  };
  const client=liveValidator('/validate',{debounceMs:0,tokenProvider:()=> 'test',csrfProvider:()=> 'csrf'});
  assert.deepEqual(await client.validate({email:'a@example.org'},['email']),{valid:true,errors:{}});
  const result=await client.validate({email:'bad'},['email']);
  assert.equal(result.valid,false);assert.deepEqual(result.errors.email,['Invalid email.']);
  assert.equal(calls[0].url.href,'https://app.example/validate');
  assert.equal(calls[0].options.headers.Authorization,'Bearer test');
  assert.equal(calls[0].options.headers['X-CSRF-Token'],'csrf');
  assert.equal(calls[0].options.headers['Precognition-Validate-Only'],'email');
  assert.equal(calls[0].options.redirect,'error');
});

test('late results are stale even if transport ignores abort',async()=>{
  const pending=[];
  globalThis.fetch=(_url,opts)=>new Promise(resolve=>pending.push({resolve,opts}));
  const client=liveValidator('/validate',{debounceMs:0});
  const first=client.validate({email:'old'},['email']);
  const second=client.validate({email:'new'},['email']);
  assert.equal(pending[0].opts.signal.aborted,true);
  pending[1].resolve(new Response(null,{status:204,headers:{'Precognition-Success':'true'}}));
  assert.equal((await second).valid,true);
  pending[0].resolve(Response.json({errors:{email:['Old error']}},{status:422}));
  assert.deepEqual(await first,{stale:true});
});

test('cancel before debounce and reject unsafe origins',async()=>{
  globalThis.fetch=()=>assert.fail('Unexpected network request');
  const client=liveValidator('/validate',{debounceMs:100});
  const first=client.validate({email:'old'},['email']);
  client.cancel();assert.deepEqual(await first,{stale:true});
  assert.throws(()=>liveValidator('https://other.example/validate'));
  await assert.rejects(client.validate({},['email','email']));
});
