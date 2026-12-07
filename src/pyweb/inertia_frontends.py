"""Vue 3 and Svelte 5 alternatives for the existing Inertia v2 starter."""
import json


VUE_APP = '''import {createApp,h} from 'vue';
import {createInertiaApp} from '@inertiajs/vue3';
import Welcome from './Welcome.vue';
import About from './About.vue';
const pages={Welcome,About};
createInertiaApp({resolve:name=>{if(!Object.hasOwn(pages,name))throw Error('Unknown page');return pages[name]},setup({el,App,props,plugin}){createApp({render:()=>h(App,props)}).use(plugin).mount(el)}});
'''
VUE_WELCOME = '''<script setup>
import {Link,router} from '@inertiajs/vue3';
const props=defineProps({message:String,details:String,extra:String,items:{type:Array,default:()=>[]},nextPage:Number});
function load(){router.get('/inertia',{page:props.nextPage},{only:['items','nextPage'],preserveState:true,preserveScroll:true})}
function reset(){router.get('/inertia',{page:1},{only:['items','nextPage'],reset:['items'],preserveState:true})}
</script>
<template><main><h1>{{ message }}</h1><Link href="/inertia/about">About</Link><p id="details">{{ details ?? 'Loading details...' }}</p><button type="button" @click="router.reload({only:['extra']})">Load optional data</button><p v-if="extra!==undefined" id="extra">{{ extra }}</p><ul id="items"><li v-for="item in items" :key="item.id">{{ item.label }}</li></ul><button v-if="nextPage!=null" type="button" @click="load">Load more</button><button type="button" @click="reset">Reset list</button></main></template>
'''
VUE_ABOUT = '''<script setup>import {Link} from '@inertiajs/vue3';</script>
<template><main><h1>About PyWeb</h1><Link href="/inertia">Home</Link></main></template>
'''
SVELTE_APP = '''import {mount} from 'svelte';
import {createInertiaApp} from '@inertiajs/svelte';
import Welcome from './Welcome.svelte';
import About from './About.svelte';
const pages={Welcome,About};
createInertiaApp({resolve:name=>{if(!Object.hasOwn(pages,name))throw Error('Unknown page');return pages[name]},setup({el,App,props}){mount(App,{target:el,props})}});
'''
SVELTE_WELCOME = '''<script>
import {Link,router} from '@inertiajs/svelte';
let {message,details,extra,items=[],nextPage}=$props();
function load(){router.get('/inertia',{page:nextPage},{only:['items','nextPage'],preserveState:true,preserveScroll:true})}
function reset(){router.get('/inertia',{page:1},{only:['items','nextPage'],reset:['items'],preserveState:true})}
</script>
<main><h1>{message}</h1><Link href="/inertia/about">About</Link><p id="details">{details ?? 'Loading details...'}</p><button type="button" onclick={()=>router.reload({only:['extra']})}>Load optional data</button>{#if extra!==undefined}<p id="extra">{extra}</p>{/if}<ul id="items">{#each items as item (item.id)}<li>{item.label}</li>{/each}</ul>{#if nextPage!=null}<button type="button" onclick={load}>Load more</button>{/if}<button type="button" onclick={reset}>Reset list</button></main>
'''
SVELTE_ABOUT = '''<script>import {Link} from '@inertiajs/svelte';</script>
<main><h1>About PyWeb</h1><Link href="/inertia">Home</Link></main>
'''


def alternative(kind):
    if kind=='vue':
        deps={'vue':'^3.5.0','@inertiajs/vue3':'^2.0.0'};plugin='@vitejs/plugin-vue';version='^5.2.0';import_plugin='import plugin from "@vitejs/plugin-vue";';extension='vue';app,welcome,about=VUE_APP,VUE_WELCOME,VUE_ABOUT
    elif kind=='svelte':
        deps={'svelte':'^5.0.0','@inertiajs/svelte':'^2.0.0'};plugin='@sveltejs/vite-plugin-svelte';version='^5.0.0';import_plugin='import {svelte as plugin} from "@sveltejs/vite-plugin-svelte";';extension='svelte';app,welcome,about=SVELTE_APP,SVELTE_WELCOME,SVELTE_ABOUT
    else:raise ValueError('Unsupported Inertia frontend')
    return {
        'package.json':json.dumps({'name':'pyweb-inertia-'+kind,'private':True,'type':'module','scripts':{'build':'vite build'},'dependencies':deps,'devDependencies':{'vite':'^6.0.0',plugin:version}},indent=2),
        'vite.config.js':'import {defineConfig} from "vite";\n'+import_plugin+'\nexport default defineConfig({plugins:[plugin()],base:"/inertia-assets/",build:{outDir:"../public/inertia",emptyOutDir:true,rollupOptions:{input:"src/app.js",output:{entryFileNames:"app.js",chunkFileNames:"[name]-[hash].js",assetFileNames:"[name]-[hash][extname]"}}}});\n',
        'src/app.js':app,'src/Welcome.'+extension:welcome,'src/About.'+extension:about,
        'README.md':'# Inertia '+kind+' integration\nRun npm install and npm run build here, then pyweb serve from the project root. Open /inertia.\n',
    }
