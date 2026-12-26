"""Static operator page, with no server data or persisted browser credentials."""
PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PyWeb Operations</title>
<style>
body{font:15px system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#172033;background:#f8fafc} h1,h2{margin:.8rem 0} section{background:white;border:1px solid #dbe2ea;border-radius:8px;padding:1rem;margin:1rem 0} label{display:inline-block;margin:.35rem}input,button,select{font:inherit;padding:.45rem .65rem;border:1px solid #aeb9c8;border-radius:5px}button{background:#fff;cursor:pointer}button:disabled{opacity:.5;cursor:default} #counts{display:flex;flex-wrap:wrap;gap:.5rem} #counts span{background:#edf2f7;border-radius:5px;padding:.5rem .8rem} .table{overflow:auto}table{border-collapse:collapse;width:100%;font-size:.9rem}td,th{padding:.6rem;border-bottom:1px solid #e0e7ef;text-align:left}td{overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere}#notice{min-height:1.5em}button.danger{color:#a11919} @media(prefers-color-scheme:dark){body{background:#111827;color:#e5e7eb}section,button,input,select{background:#1f2937;color:#e5e7eb;border-color:#475569}#counts span{background:#374151}td,th{border-color:#475569}button.danger{color:#fca5a5}}
</style></head><body>
<h1>PyWeb Operations</h1><p>Queue monitoring and management · Shared database</p>
<section><label>Operator token <input id="token" type="password" autocomplete="off" spellcheck="false"></label><button id="load">Refresh</button> <button id="lock">Clear session</button> <label><input id="auto" type="checkbox"> Refresh every 5 seconds</label><p id="notice" role="status" aria-live="polite"></p></section>
<section><h2>Queue overview</h2><div id="counts"></div></section>
<section><h2>Jobs</h2><label>State <select id="state"><option value="">All states</option><option>pending</option><option>waiting</option><option>running</option><option>failed</option><option>done</option><option>cancelled</option><option>callback_waiting</option><option>callback_skipped</option></select></label><label>Group ID <input id="filter-group" maxlength="32"></label><button id="filter">Apply filters</button>
<div class="table"><table><thead><tr><th>ID</th><th>Job</th><th>State</th><th>Attempts</th><th>Group</th><th>Action</th></tr></thead><tbody id="jobs"></tbody></table></div><button id="first">Newest</button> <button id="older" disabled>Older</button></section>
<section><h2>Group and callback details</h2><label>Group ID <input id="group" maxlength="32"></label><button id="inspect">Inspect group</button> <button id="cancel" class="danger" disabled>Cancel unfinished jobs</button><pre id="details"></pre></section>
<section><h2>Attempt history</h2><label>History window <select id="history-window"><option value="15">15 minutes</option><option value="60" selected>60 minutes</option><option value="240">4 hours</option></select></label><button id="history-load">Load history</button><p id="history-summary"></p><div class="table"><table><thead><tr><th>Minute (UTC)</th><th>Attempts</th><th>Done</th><th>Failed</th><th>Retried</th><th>Average runtime (ms)</th></tr></thead><tbody id="history-rows"></tbody></table></div><h3>Recently recorded worker activity</h3><pre id="history-workers"></pre></section>
<section><h2>Live worker supervision</h2><button id="workers-load">Refresh workers</button><p id="worker-summary"></p><div class="table"><table><thead><tr><th>Worker</th><th>State</th><th>Pause requested</th><th>Last heartbeat (UTC)</th><th>Action</th></tr></thead><tbody id="worker-rows"></tbody></table></div></section>
<section><h2>Request diagnostics</h2><label>HTTP status <input id="request-status" type="number" min="100" max="599" placeholder="Any"></label><label>Minimum duration (ms) <input id="request-slow" type="number" min="0" max="3600000" placeholder="Any"></label><button id="requests-load">Inspect requests</button><p id="request-summary"></p><div class="table"><table><thead><tr><th>Time (UTC)</th><th>Request ID</th><th>Method</th><th>Route</th><th>Status</th><th>Duration (ms)</th><th>SQL executions</th></tr></thead><tbody id="request-rows"></tbody></table></div><button id="requests-older" disabled>Older requests</button></section>
<section><h2>Diagnostic watchers</h2><label>Watcher <select id="watch-kind"><option value="">All</option><option>query</option><option>exception</option><option>log</option><option>cache</option><option>mail</option><option>notification</option><option>schedule</option><option>model</option><option>redis</option><option>http</option></select></label><label><input id="watch-slow" type="checkbox">Slow queries only</label><label>Correlation ID <input id="watch-correlation" maxlength="32" pattern="[a-f0-9]{32}"></label><button id="watch-load">Inspect events</button><p id="watch-summary"></p><div class="table"><table><thead><tr><th>Time (UTC)</th><th>Correlation</th><th>Kind</th><th>Action</th><th>Outcome</th><th>Duration (ms)</th><th>HTTP status</th><th>Count</th></tr></thead><tbody id="watch-rows"></tbody></table></div><button id="watch-older" disabled>Older events</button></section>
<section><h2>Request metrics</h2><pre id="metrics"></pre></section>
<script nonce="__NONCE__">
const el=id=>document.getElementById(id), groupPattern=/^[a-f0-9]{32}$/;
let busy=false, before=null, next=null, inspected=null, epoch=0, controller=null;
let requestNext=null, requestFilter=new URLSearchParams();
let watchNext=null, watchFilter=new URLSearchParams();
const controls=['load','filter','first','inspect','cancel','older','history-load','workers-load','requests-load','requests-older','watch-load','watch-older'];
function notice(value){el('notice').textContent=value;}
function sync(){for(const id of controls)el(id).disabled=busy;el('older').disabled=busy||next===null;el('requests-older').disabled=busy||requestNext===null;el('watch-older').disabled=busy||watchNext===null;el('cancel').disabled=busy||inspected===null;for(const id of ['jobs','worker-rows'])for(const b of el(id).querySelectorAll('button'))b.disabled=busy;}
function clearData(){for(const id of ['counts','jobs','details','metrics','history-summary','history-rows','history-workers','worker-summary','worker-rows','request-summary','request-rows','watch-summary','watch-rows'])el(id).replaceChildren();watchNext=null;watchFilter=new URLSearchParams();requestNext=null;requestFilter=new URLSearchParams();next=null;inspected=null;sync();}
function lock(){epoch++;controller?.abort();el('token').value='';el('auto').checked=false;before=null;clearData();notice('Session cleared.');}
async function api(path,method='GET'){
  const token=el('token').value;if(!token)throw Error('Enter an operator token.');
  const response=await fetch(location.pathname.replace(/\/$/,'')+path,{method,headers:{Authorization:'Bearer '+token},credentials:'same-origin',cache:'no-store',redirect:'error',signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])});
  if(!response.ok)throw Error('HTTP '+response.status);
  return response.json();
}
async function perform(fn){if(busy)return;busy=true;const id=epoch;controller=new AbortController();sync();try{await fn(id);if(id===epoch)notice('Updated.');}catch(e){if(id===epoch){clearData();notice(e.message||'Request failed.');}}finally{busy=false;controller=null;sync();}}
function cell(row,value){const td=document.createElement('td');td.textContent=value??'—';row.append(td);return td;}
function button(td,label,fn){const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=fn;td.append(b);}
async function refresh(id){
  const params=new URLSearchParams({limit:'25'}),state=el('state').value,group=el('filter-group').value.trim();
  if(state)params.set('state',state);if(group){if(!groupPattern.test(group))throw Error('Invalid group ID.');params.set('group',group);}if(before!==null)params.set('before',String(before));
  const result=await api('/queues?'+params), metrics=await api('/metrics');if(id!==epoch)return;
  el('counts').replaceChildren();for(const [key,value] of Object.entries({...result.counts,ready:result.ready,expired_leases:result.expired_leases})){const span=document.createElement('span');span.textContent=key+': '+value;el('counts').append(span);}
  el('jobs').replaceChildren();for(const job of result.jobs){const row=document.createElement('tr');cell(row,job.id);cell(row,job.name+(job.is_callback?' (callback)':''));cell(row,job.state+(job.lease_expired?' (lease expired)':''));cell(row,job.attempts);const groupCell=cell(row,job.group_id);if(job.group_id)button(groupCell,'Inspect',()=>{el('group').value=job.group_id;perform(inspect);});const action=cell(row,'');if(job.state==='failed'&&Number.isSafeInteger(job.id))button(action,'Retry',()=>{if(confirm('Retry job '+job.id+'?'))perform(async id=>{await api('/queues/'+job.id+'/retry','POST');if(id===epoch)await refresh(id);});});el('jobs').append(row);}
  next=result.next_before;el('metrics').textContent=JSON.stringify(metrics,null,2);
}
async function inspect(id){const group=el('group').value.trim();if(!groupPattern.test(group))throw Error('Invalid group ID.');const data=await api('/groups/'+group);if(id!==epoch)return;inspected=group;el('details').textContent=JSON.stringify(data,null,2);}
async function loadHistory(id){
  const result=await api('/queue-history?minutes='+el('history-window').value);
  if(id!==epoch)return;
  for(const key of ['history-summary','history-rows','history-workers'])el(key).replaceChildren();
  if(!result.enabled){el('history-summary').textContent='Attempt recording is disabled.';return;}
  el('history-summary').textContent=result.attempts+' recorded attempts · Average runtime: '+(result.average_runtime_ms??'—')+' ms';
  const peak=Math.max(1,...result.points.map(p=>p.done+p.failed+p.retried));
  for(const point of result.points){const total=point.done+point.failed+point.retried;if(!total)continue;const row=document.createElement('tr');cell(row,new Date(point.minute*1000).toISOString());const count=cell(row,total);const bar=document.createElement('meter');bar.min=0;bar.max=peak;bar.value=total;bar.setAttribute('aria-label',total+' recorded attempts');count.append(' ',bar);cell(row,point.done);cell(row,point.failed);cell(row,point.retried);cell(row,point.average_runtime_ms);el('history-rows').append(row);}
  el('history-workers').textContent=JSON.stringify(result.workers,null,2);
}
async function loadWorkers(id){
  const result=await api('/workers');if(id!==epoch)return;
  el('worker-rows').replaceChildren();
  el('worker-summary').textContent=result.enabled?'Recent worker registrations (maximum 100).':'Worker supervision is disabled.';
  if(!result.enabled)return;
  for(const worker of result.workers){
    const row=document.createElement('tr');cell(row,worker.id);cell(row,worker.state);cell(row,worker.pause_requested?'Yes':'No');cell(row,new Date(worker.last_seen*1000).toISOString());const action=cell(row,'');
    if(worker.state!=='stopped'&&groupPattern.test(worker.id)){
      const operation=worker.pause_requested?'resume':'pause';
      button(action,operation==='pause'?'Pause':'Resume',()=>{if(confirm(operation+' worker '+worker.id+'? Active jobs will not be interrupted.'))perform(async id=>{await api('/workers/'+worker.id+'/'+operation,'POST');if(id===epoch)await loadWorkers(id);});});
    }
    el('worker-rows').append(row);
  }
}
async function loadRequests(id,older=false){
  if(!older){
    if(!el('request-status').validity.valid||!el('request-slow').validity.valid)throw Error('Invalid request filter.');
    requestFilter=new URLSearchParams({limit:'25'});
    if(el('request-status').value)requestFilter.set('status',el('request-status').value);
    if(el('request-slow').value)requestFilter.set('slow_ms',el('request-slow').value);
  }
  const params=new URLSearchParams(requestFilter);if(older&&requestNext!==null)params.set('before',String(requestNext));
  const result=await api('/requests?'+params);if(id!==epoch)return;
  el('request-rows').replaceChildren();requestNext=result.next_before;
  el('request-summary').textContent=result.enabled?result.entries.length+' request records shown.':'Request diagnostics are disabled.';
  for(const entry of result.entries){
    const row=document.createElement('tr');cell(row,new Date(entry.recorded*1000).toISOString());cell(row,entry.request_id);cell(row,entry.method);cell(row,entry.route);cell(row,entry.status+(entry.incomplete?' (incomplete)':''));cell(row,entry.duration_ms);cell(row,entry.queries);el('request-rows').append(row);
  }
}
async function loadWatchers(id,older=false){
  if(!older){
    const correlation=el('watch-correlation').value.trim();if(correlation&&!groupPattern.test(correlation))throw Error('Invalid correlation ID.');
    watchFilter=new URLSearchParams({limit:'25'});if(correlation)watchFilter.set('correlation',correlation);
    if(el('watch-kind').value)watchFilter.set('kind',el('watch-kind').value);
    if(el('watch-slow').checked)watchFilter.set('slow','true');
  }
  const params=new URLSearchParams(watchFilter);if(older&&watchNext!==null)params.set('before',String(watchNext));
  const data=await api('/watchers?'+params);if(id!==epoch)return;
  el('watch-rows').replaceChildren();watchNext=data.next_before;el('watch-summary').textContent=data.enabled?data.entries.length+' events shown.':'Diagnostic watchers are disabled.';
  for(const e of data.entries){const row=document.createElement('tr');cell(row,new Date(e.recorded*1000).toISOString());cell(row,e.correlation);cell(row,e.kind);cell(row,e.action+(e.slow?' (slow)':''));cell(row,e.outcome);cell(row,e.duration_ms);cell(row,e.status);cell(row,e.count);el('watch-rows').append(row);}
}
el('watch-load').onclick=()=>perform(id=>loadWatchers(id));
el('watch-older').onclick=()=>perform(id=>loadWatchers(id,true));
el('requests-load').onclick=()=>perform(id=>loadRequests(id));
el('requests-older').onclick=()=>perform(id=>loadRequests(id,true));
el('workers-load').onclick=()=>perform(loadWorkers);
el('history-load').onclick=()=>perform(loadHistory);
el('load').onclick=()=>perform(refresh);el('lock').onclick=lock;el('token').oninput=()=>{epoch++;controller?.abort();clearData();before=null;notice('');};
el('filter').onclick=el('first').onclick=()=>{before=null;perform(refresh);};el('older').onclick=()=>{if(next!==null){before=next;perform(refresh);}};
el('inspect').onclick=()=>perform(inspect);el('group').oninput=()=>{inspected=null;el('details').replaceChildren();sync();};
el('cancel').onclick=()=>{const group=inspected;if(group&&confirm('Cancel unfinished jobs in group '+group+'? Running work may already have side effects.'))perform(async id=>{await api('/groups/'+group+'/cancel','POST');if(id!==epoch)return;await refresh(id);if(id===epoch){el('group').value=group;await inspect(id);}});};
setInterval(()=>{if(el('auto').checked&&el('token').value&&!busy)perform(refresh);},5000);sync();
</script></body></html>'''
