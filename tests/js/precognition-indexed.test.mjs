import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const load=async path=>import("data:text/javascript;base64,"+Buffer.from(await readFile(new URL(path,import.meta.url))).toString("base64"));
const {Preview}=await load("../../src/pyweb/templates/precognition/client.mjs.tmpl");
const {liveValidator}=await load("../../src/pyweb/templates/application/public/pyweb-precognition.mjs.tmpl");
const ok=()=>new Response(null,{status:204,headers:{"Precognition-Success":"true"}});
const client=(opts={})=>new Preview("/validate",{indexed:true,delay:0,request:ok,...opts});
test("indexed selection header",async()=>{
  const p=client({request:(_,o)=>{assert.equal(o.headers.get("Precognition-Validate-Only"),"items.0.qty");return ok();}});
  assert.deepEqual(await p.validate({},["items.0.qty"]),{errors:{}});
});
test("flat mode stays opt-in",async()=>await assert.rejects(client({indexed:false}).validate({},["items.0.qty"])));
test("noncanonical index",async()=>await assert.rejects(client().validate({},["items.01.qty"])));
test("overlapping paths",async()=>await assert.rejects(client().validate({},["items","items.0.qty"])));
test("prototype field denied",async()=>await assert.rejects(client().validate({},["items.constructor"])));
test("depth limit",async()=>await assert.rejects(client().validate({},[Array(14).fill("a").join(".")])));
test("ancestor errors",async()=>{
  const p=client({request:()=>Response.json({errors:{"items.0":["Unknown field"],"items.1.qty":["Other"],_payload:["Invalid"]}},{status:422})});
  assert.deepEqual(Object.keys((await p.validate({},["items.0.qty"])).errors),["items.0","_payload"]);
});
test("descendant errors",async()=>{
  const p=client({request:()=>Response.json({errors:{"items.2.qty":["Invalid"]}},{status:422})});
  assert.deepEqual(Object.keys((await p.validate({},["items"])).errors),["items.2.qty"]);
});
test("generated starter indexed paths and selection snapshot",async()=>{
  globalThis.location={origin:"https://app.example"};
  const fields=["items.0.qty"];
  globalThis.fetch=async(_,o)=>{assert.equal(o.headers["Precognition-Validate-Only"],"items.0.qty");return ok();};
  const p=liveValidator("/validate",{indexed:true,debounceMs:1});
  const result=p.validate({},fields);fields[0]="other";
  assert.equal((await result).valid,true);
});
test("starter rejects nonfinite input",async()=>{
  globalThis.location={origin:"https://app.example"};
  await assert.rejects(liveValidator("/validate",{indexed:true}).validate({qty:Infinity},["items.0.qty"]));
});
