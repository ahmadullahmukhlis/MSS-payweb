import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const source=await readFile(new URL("../../src/pyweb/templates/precognition/client.mjs.tmpl",import.meta.url),"utf8");
const {Preview}=await import("data:text/javascript;base64,"+Buffer.from(source).toString("base64"));
const success=()=>new Response(null,{status:204,headers:{"Precognition-Success":"true"}});
const invalid=errors=>Response.json({errors},{status:422});

test("callback validation",()=>{
  assert.throws(()=>new Preview("/validate",{request:0}));
  assert.throws(()=>new Preview("/validate",{headers:0}));
});
test("budget validation",()=>{
  assert.throws(()=>new Preview("/validate",{maxResponseBytes:0}));
  assert.throws(()=>new Preview("/validate",{maxErrors:1001}));
});
test("reject non-object and non-finite input",async()=>{
  const client=new Preview("/validate",{request:()=>assert.fail("unexpected request")});
  await assert.rejects(client.validate(null,["email"]));
  await assert.rejects(client.validate([],["email"]));
  await assert.rejects(client.validate({email:Infinity},["email"]));
});
test("case insensitive reserved headers",async()=>{
  const client=new Preview("/validate",{delay:0,headers:()=>({"precognition":"false","content-type":"text/plain","x-csrf-token":"test"}),request:(_,options)=>{
    assert.equal(options.headers.get("Precognition"),"true");
    assert.equal(options.headers.get("Content-Type"),"application/json");
    assert.equal(options.headers.get("X-CSRF-Token"),"test");
    return success();
  }});
  assert.deepEqual(await client.validate({},["email"]),{errors:{}});
});
test("selection snapshot survives caller mutation",async()=>{
  const fields=["email"];
  const client=new Preview("/validate",{delay:1,request:(_,options)=>{
    assert.equal(options.headers.get("Precognition-Validate-Only"),"email");
    return invalid({email:["Invalid"],other:["Hidden"]});
  }});
  const promise=client.validate({},fields);fields[0]="other";
  assert.deepEqual(Object.keys((await promise).errors),["email"]);
});
test("cancellation stops debounce",async()=>{
  const client=new Preview("/validate",{delay:100,request:()=>assert.fail("unexpected request")});
  const promise=client.validate({},["email"]);client.cancel();
  assert.equal(await promise,null);
});
test("declared response size limit",async()=>{
  const client=new Preview("/validate",{delay:0,maxResponseBytes:20,request:()=>new Response("{}",{status:422,headers:{"Content-Type":"application/json","Content-Length":"999"}})});
  await assert.rejects(client.validate({},["email"]),/too large/);
});
test("streamed response size limit",async()=>{
  const client=new Preview("/validate",{delay:0,maxResponseBytes:20,request:()=>invalid({email:["x".repeat(100)]})});
  await assert.rejects(client.validate({},["email"]),/too large/);
});
test("invalid media type",async()=>{
  const client=new Preview("/validate",{delay:0,request:()=>new Response("{}",{status:422})});
  await assert.rejects(client.validate({},["email"]),/Invalid validation response/);
});
test("bounded error counts and nested filtering",async()=>{
  const client=new Preview("/validate",{delay:0,maxErrors:1,request:()=>invalid({"email.address":["Invalid"],other:["Hidden"]})});
  assert.deepEqual(Object.keys((await client.validate({},["email"])).errors),["email.address"]);
  const excess=new Preview("/validate",{delay:0,maxErrors:1,request:()=>invalid({email:["one","two"]})});
  await assert.rejects(excess.validate({},["email"]),/Too many/);
});
