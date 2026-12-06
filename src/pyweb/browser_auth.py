"""Shared browser-only API client and account widget for Vite starters.
Tokens live in memory; use same-origin HTTPS and reviewed session design for production.
"""
API = '''async function request(path, options={}, token='') {
  const headers=new Headers(options.headers); if(options.body) headers.set('Content-Type','application/json');
  if(token) headers.set('Authorization',`Bearer ${token}`);
  const r=await fetch('/api'+path,{...options,headers,cache:'no-store'});
  if(!r.ok){const e=await r.json().catch(()=>null);throw Error(typeof e?.detail==='string'?e.detail:`HTTP ${r.status}`);}
  return r.status===204?undefined:r.json();
}
export const health=()=>request('/health');
export const login=(email,password)=>authenticate('login',email,password);
export const authenticate=(mode,email,password)=>request('/auth/'+mode,{method:'POST',body:JSON.stringify({email,password})});
export const me=token=>request('/auth/me',{},token);
export const logout=token=>request('/auth/logout',{method:'POST'},token);
'''
WIDGET = '''import {health,authenticate,me,logout} from './api.js';
export function mountAccount(root){
  root.innerHTML=`<button type="button" data-check>Check API</button><section data-guest><h2 data-title>Sign in</h2><form><label>Email<input name="email" type="email" autocomplete="email" required></label><label>Password<input name="password" type="password" minlength="12" required autocomplete="current-password"></label><button type="submit" data-submit>Sign in</button><button type="button" data-switch>Switch to registration</button></form></section><section data-account hidden><h2>Dashboard</h2><p data-user></p><button type="button" data-logout>Sign out</button></section><p role="status">Ready</p>`;
  const q=s=>root.querySelector(s), status=q('[role=status]'), form=q('form'); let token='',mode='login';
  const busy=value=>root.querySelectorAll('button').forEach(b=>b.disabled=value);
  const clear=()=>{token='';q('[data-user]').textContent='';q('[data-account]').hidden=true;q('[data-guest]').hidden=false;};
  q('[data-check]').onclick=async()=>{try{status.textContent=(await health()).status}catch(e){status.textContent=e.message}};
  q('[data-switch]').onclick=()=>{mode=mode==='login'?'register':'login';q('[data-title]').textContent=mode==='login'?'Sign in':'Create account';q('[data-submit]').textContent=mode==='login'?'Sign in':'Register';q('[data-switch]').textContent=mode==='login'?'Switch to registration':'Switch to sign in';form.elements.password.autocomplete=mode==='login'?'current-password':'new-password';};
  form.onsubmit=async e=>{e.preventDefault();busy(true);try{token=(await authenticate(mode,form.elements.email.value,form.elements.password.value)).access_token;const user=await me(token);q('[data-user]').textContent='Signed in as '+user.email;q('[data-guest]').hidden=true;q('[data-account]').hidden=false;status.textContent='Signed in'}catch(e){clear();status.textContent=e.message}finally{form.elements.password.value='';busy(false)}};
  q('[data-logout]').onclick=async()=>{busy(true);try{await logout(token);clear();status.textContent='Signed out'}catch(e){status.textContent=e.message}finally{busy(false)}};
  return ()=>{token='';root.replaceChildren();};
}
'''
CSS = '''label{display:block;margin:12px 0}input{display:block;width:100%;box-sizing:border-box;padding:10px;margin:4px 0;font:inherit}button{margin:4px 8px 4px 0}button:disabled{opacity:.55}section[hidden]{display:none}'''
REACT = '''import React,{useEffect,useRef} from 'react';import {createRoot} from 'react-dom/client';import {mountAccount} from './account.js';import './style.css';function App(){const root=useRef(null);useEffect(()=>mountAccount(root.current),[]);return <main><h1>PyWeb + React</h1><div ref={root}/></main>}createRoot(document.getElementById('app')).render(<App/>);'''
VUE = '''<script setup>import {ref,onMounted,onBeforeUnmount} from 'vue';import {mountAccount} from './account.js';const root=ref(null);let cleanup;onMounted(()=>{cleanup=mountAccount(root.value)});onBeforeUnmount(()=>cleanup?.());</script><template><main><h1>PyWeb + Vue</h1><div ref="root"></div></main></template>'''
SVELTE = '''<script>import {onMount} from 'svelte';import {mountAccount} from './account.js';let root;onMount(()=>mountAccount(root));</script><main><h1>PyWeb + Svelte</h1><div bind:this={root}></div></main>'''
VANILLA = '''import {mountAccount} from './account.js';import './style.css';document.querySelector('#app').innerHTML='<main><h1>PyWeb + JavaScript</h1><div id="account"></div></main>';mountAccount(document.querySelector('#account'));'''
