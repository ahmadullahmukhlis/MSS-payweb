"""Self-contained TypeScript web starters; no external scaffolding required."""
import json
from pathlib import Path

BUILTIN_TS = ('angular', 'next', 'nuxt')
API = '''export type User = { id: number; email: string };
export type Health = { status: string; framework: string };
type Token = { access_token: string; token_type: string; expires_in: number };

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(`/api${path}`, { ...options, headers, cache: 'no-store' });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
export const api = {
  health: () => request<Health>('/health'),
  authenticate: (mode: 'login' | 'register', email: string, password: string) =>
    request<Token>(`/auth/${mode}`, { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: (token: string) => request<User>('/auth/me', {}, token),
  logout: (token: string) => request<void>('/auth/logout', { method: 'POST' }, token),
};
'''
CSS = '''*{box-sizing:border-box}body{margin:0;background:#f3f5f9;color:#172539;font:16px/1.6 system-ui,sans-serif}main{max-width:720px;margin:7vh auto;padding:32px;background:#fff;border:1px solid #dce2ea;border-radius:16px;box-shadow:0 10px 40px #1725390c}h1{line-height:1.15;margin:12px 0}h2{font-size:1.25rem}header{border-bottom:1px solid #e4e9ef;margin-bottom:24px;padding-bottom:16px}.eyebrow{color:#1762a2;font-weight:700;font-size:.8rem;letter-spacing:.12em;text-transform:uppercase}label{display:block;margin:12px 0;font-weight:600}input{display:block;width:100%;padding:12px;border:1px solid #aab6c5;border-radius:8px;font:inherit}button{background:#175aa1;color:white;border:0;border-radius:8px;padding:10px 16px;font:inherit;cursor:pointer;margin:4px 8px 4px 0}button.secondary{background:#e9eff6;color:#172539}button:disabled{opacity:.6;cursor:wait}a{color:#175aa1}.notice{min-height:1.6em;overflow-wrap:anywhere}button:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid #2a85dd;outline-offset:3px}@media(max-width:760px){main{margin:16px;padding:20px}}
'''
TS_CONFIG = {'compilerOptions': {'target':'ES2022','module':'ESNext','moduleResolution':'bundler','strict':True,'skipLibCheck':True,'experimentalDecorators':True,'lib':['ES2022','DOM'],'useDefineForClassFields':False},'angularCompilerOptions':{'strictTemplates':True},'include':['src/**/*.ts']}
ANGULAR_APP = '''import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { api, type User } from './api';

@Component({ selector: 'app-root', standalone: true, imports: [FormsModule], templateUrl: './app.html' })
export class App {
  user = signal<User | null>(null);
  status = signal('Ready');
  busy = signal(false);
  mode = signal<'login' | 'register'>('login');
  email = ''; password = ''; private token = '';
  async check() { try { this.status.set((await api.health()).status); } catch(e) { this.status.set(String(e)); } }
  async submit() {
    this.busy.set(true);
    try {
      const result = await api.authenticate(this.mode(), this.email, this.password);
      this.token = result.access_token;
      this.user.set(await api.me(this.token)); this.status.set('Signed in');
    } catch(e) { this.token = ''; this.user.set(null); this.status.set(String(e)); }
    finally { this.password = ''; this.busy.set(false); }
  }
  async logout() {
    this.busy.set(true);
    try { await api.logout(this.token); this.token = ''; this.user.set(null); this.status.set('Signed out'); }
    catch(e) { this.status.set(String(e)); } finally { this.busy.set(false); }
  }
}
'''
ANGULAR_HTML = '''<main><header><div class="eyebrow">MSS PyWeb · Angular</div><h1>Welcome to PyWeb</h1><p>Your Python backend and Angular starter are ready.</p><button class="secondary" (click)="check()">Check API</button></header>
@if (user(); as account) {<h2>Dashboard</h2><p>Signed in as {{ account.email }}</p><button [disabled]="busy()" (click)="logout()">Sign out</button>}
@else {<h2>{{ mode() === 'login' ? 'Sign in' : 'Create account' }}</h2><form (ngSubmit)="submit()"><label>Email<input name="email" type="email" [(ngModel)]="email" required autocomplete="email"></label><label>Password<input name="password" type="password" [(ngModel)]="password" required minlength="12" [attr.autocomplete]="mode() === 'login' ? 'current-password' : 'new-password'"></label><button type="submit" [disabled]="busy()">{{ mode() === 'login' ? 'Sign in' : 'Register' }}</button><button type="button" class="secondary" [disabled]="busy()" (click)="mode.set(mode() === 'login' ? 'register' : 'login')">Switch to {{ mode() === 'login' ? 'registration' : 'sign in' }}</button></form>}
<p class="notice" role="status">{{ status() }}</p><p><a href="http://127.0.0.1:8000/docs">Backend API documentation</a></p></main>'''
NEXT_PAGE = ''''use client';
import { useState, type FormEvent } from 'react';
import { api, type User } from '../lib/api';
export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState('');
  const [status, setStatus] = useState('Ready');
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  async function check() { try { setStatus((await api.health()).status); } catch(e) { setStatus(String(e)); } }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true);
    try { const result = await api.authenticate(mode, email, password); setUser(await api.me(result.access_token)); setToken(result.access_token); setStatus('Signed in'); }
    catch(e) { setToken(''); setUser(null); setStatus(String(e)); }
    finally { setPassword(''); setBusy(false); }
  }
  async function logout() { setBusy(true); try { await api.logout(token); setToken(''); setUser(null); setStatus('Signed out'); } catch(e) { setStatus(String(e)); } finally { setBusy(false); } }
  return <main><header><div className="eyebrow">MSS PyWeb · Next.js</div><h1>Welcome to PyWeb</h1><p>Your Python backend and Next.js starter are ready.</p><button className="secondary" onClick={check}>Check API</button></header>
    {user ? <><h2>Dashboard</h2><p>Signed in as {user.email}</p><button disabled={busy} onClick={logout}>Sign out</button></> : <><h2>{mode === 'login' ? 'Sign in' : 'Create account'}</h2><form onSubmit={submit}><label>Email<input type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<input type="password" required minLength={12} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>{mode === 'login' ? 'Sign in' : 'Register'}</button><button type="button" className="secondary" disabled={busy} onClick={()=>setMode(mode === 'login' ? 'register' : 'login')}>Switch to {mode === 'login' ? 'registration' : 'sign in'}</button></form></>}
    <p className="notice" role="status">{status}</p><p><a href="http://127.0.0.1:8000/docs">Backend API documentation</a></p></main>;
}
'''
NUXT_APP = '''<script setup lang="ts">
import { ref } from 'vue';
import { api, type User } from '../lib/api';
const user = ref<User | null>(null), status = ref('Ready'), busy = ref(false);
const mode = ref<'login' | 'register'>('login'), email = ref(''), password = ref('');
let token = '';
async function check() { try { status.value = (await api.health()).status; } catch(e) { status.value = String(e); } }
async function submit() { busy.value = true; try { const result = await api.authenticate(mode.value, email.value, password.value); token = result.access_token; user.value = await api.me(token); status.value = 'Signed in'; } catch(e) { token = ''; user.value = null; status.value = String(e); } finally { password.value = ''; busy.value = false; } }
async function logout() { busy.value = true; try { await api.logout(token); token = ''; user.value = null; status.value = 'Signed out'; } catch(e) { status.value = String(e); } finally { busy.value = false; } }
</script>
<template><main><header><div class="eyebrow">MSS PyWeb · Nuxt</div><h1>Welcome to PyWeb</h1><p>Your Python backend and Nuxt starter are ready.</p><button class="secondary" @click="check">Check API</button></header>
<section v-if="user"><h2>Dashboard</h2><p>Signed in as {{ user.email }}</p><button :disabled="busy" @click="logout">Sign out</button></section>
<section v-else><h2>{{ mode === 'login' ? 'Sign in' : 'Create account' }}</h2><form @submit.prevent="submit"><label>Email<input v-model="email" type="email" required autocomplete="email"></label><label>Password<input v-model="password" type="password" required minlength="12" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"></label><button :disabled="busy">{{ mode === 'login' ? 'Sign in' : 'Register' }}</button><button type="button" class="secondary" :disabled="busy" @click="mode = mode === 'login' ? 'register' : 'login'">Switch to {{ mode === 'login' ? 'registration' : 'sign in' }}</button></form></section><p class="notice" role="status">{{ status }}</p><p><a href="http://127.0.0.1:8000/docs">Backend API documentation</a></p></main></template>
'''

def starter_files(kind):
    def j(value): return json.dumps(value, indent=2) + '\n'
    manifest = {'name': 'pyweb-'+kind, 'version':'0.1.0', 'private':True, 'engines':{'node':'>=22.12.0'}}
    if kind == 'angular':
        deps = {f'@angular/{part}':'^21.0.0' for part in ('core','common','compiler','forms','platform-browser')}
        deps.update({'rxjs':'^7.8.0','tslib':'^2.8.0'})
        manifest.update(scripts={'dev':'ng serve --host 127.0.0.1 --port 4200','build':'ng build','ng':'ng'},dependencies=deps,devDependencies={'@angular/build':'^21.0.0','@angular/cli':'^21.0.0','@angular/compiler-cli':'^21.0.0','typescript':'~5.9.2'})
        workspace={'$schema':'./node_modules/@angular/cli/lib/config/schema.json','version':1,'projects':{'pyweb':{'projectType':'application','root':'','sourceRoot':'src','architect':{'build':{'builder':'@angular/build:application','options':{'browser':'src/main.ts','index':'src/index.html','tsConfig':'tsconfig.json','styles':['src/styles.css'],'outputPath':'dist/pyweb'},'configurations':{'production':{'optimization':True},'development':{'optimization':False,'sourceMap':True}},'defaultConfiguration':'production'},'serve':{'builder':'@angular/build:dev-server','options':{'proxyConfig':'proxy.conf.cjs'},'configurations':{'development':{'buildTarget':'pyweb:build:development'},'production':{'buildTarget':'pyweb:build:production'}},'defaultConfiguration':'development'}}}}}
        files={'angular.json':j(workspace),'tsconfig.json':j(TS_CONFIG),'proxy.conf.cjs':"module.exports = {'/api/**': {target: process.env.PYWEB_API_URL || 'http://127.0.0.1:8000', changeOrigin: true}};\n",'src/index.html':'<!doctype html><html lang="en"><head><meta charset="utf-8"><base href="/"><meta name="viewport" content="width=device-width, initial-scale=1"><title>PyWeb + Angular</title></head><body><app-root></app-root></body></html>', 'src/main.ts':"import { bootstrapApplication } from '@angular/platform-browser';\nimport { provideZonelessChangeDetection } from '@angular/core';\nimport { App } from './app';\nbootstrapApplication(App, { providers: [provideZonelessChangeDetection()] }).catch(console.error);\n",'src/app.ts':ANGULAR_APP,'src/app.html':ANGULAR_HTML,'src/api.ts':API,'src/styles.css':CSS}
    elif kind == 'next':
        manifest.update(scripts={'dev':'next dev --hostname 127.0.0.1 --port 3000','build':'next build','start':'next start --hostname 127.0.0.1 --port 3000'},dependencies={'next':'^16.0.0','react':'^19.2.0','react-dom':'^19.2.0'},devDependencies={'typescript':'^5.9.0','@types/node':'^22.0.0','@types/react':'^19.0.0','@types/react-dom':'^19.0.0'})
        files={'next.config.mjs':"const backend = (process.env.PYWEB_API_URL || 'http://127.0.0.1:8000').replace(/\\/$/, '');\nexport default { async rewrites() { return [{source:'/api/:path*', destination:`${backend}/api/:path*`}]; } };\n",'tsconfig.json':j({'compilerOptions':{'target':'ES2017','lib':['dom','dom.iterable','esnext'],'strict':True,'noEmit':True,'skipLibCheck':True,'esModuleInterop':True,'module':'esnext','moduleResolution':'bundler','resolveJsonModule':True,'isolatedModules':True,'jsx':'react-jsx','incremental':True,'plugins':[{'name':'next'}]},'include':['next-env.d.ts','**/*.ts','**/*.tsx','.next/types/**/*.ts','.next/dev/types/**/*.ts'],'exclude':['node_modules']}),'app/layout.tsx':"import type { ReactNode } from 'react';\nimport './globals.css';\nexport const metadata = { title: 'PyWeb + Next.js' };\nexport default function Layout({children}:{children:ReactNode}) {return <html lang=\"en\"><body>{children}</body></html>;}\n",'app/page.tsx':NEXT_PAGE,'app/globals.css':CSS,'lib/api.ts':API}
    elif kind == 'nuxt':
        manifest.update(type='module',scripts={'dev':'nuxt dev --host 127.0.0.1 --port 3000','build':'nuxt build','preview':'nuxt preview'},dependencies={'nuxt':'^4.2.0','vue':'^3.5.0','vue-router':'^4.5.0'},devDependencies={'typescript':'^5.9.0'})
        files={'nuxt.config.ts':"const backend = (process.env.PYWEB_API_URL || 'http://127.0.0.1:8000').replace(/\\/$/, '');\nexport default defineNuxtConfig({ css: ['~/assets/main.css'], routeRules: {'/api/**': {proxy: `${backend}/api/**`}}, devtools: {enabled: false} });\n",'tsconfig.json':j({'extends':'./.nuxt/tsconfig.json'}),'app/app.vue':NUXT_APP,'app/assets/main.css':CSS,'lib/api.ts':API}
    else: raise ValueError('Unknown TypeScript starter')
    files['package.json']=j(manifest)
    files['.gitignore']='node_modules/\ndist/\n.next/\n.nuxt/\n.output/\n.angular/\n*.tsbuildinfo\nnext-env.d.ts\n.env*\n'
    files['README.md']=f'''# PyWeb + {kind}\n\nNode.js 22.12+ (Node 24 recommended). Run `npm install`, then `npm run dev` or `npm run build`. In the project root, run `pyweb migrate` and `pyweb dev --with-frontend` to start both services. The starter proxies `/api` to PyWeb (default port 8000; set PYWEB_API_URL for standalone npm commands). Set the backend URL at build/configuration time for production.\n\nThe welcome page includes health check, registration, sign-in, current-user dashboard and logout. Bearer tokens are held only in component memory; refreshing clears the local session but does not revoke the server token. Use sign out to revoke it. This is an alpha demo, not a production session/authentication design. Use HTTPS and review security before deployment.\n\nFor Angular native CLI use `npm run ng -- generate component features/example`. Next.js and Nuxt use their local npm scripts and file-based conventions.\n'''
    return files


def write_starter(root: Path, kind: str):
    for relative, content in starter_files(kind).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
