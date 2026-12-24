import { createRequire } from 'module'; import fs from 'fs'; import zlib from 'zlib';
const require = createRequire('/home/user/ATR_breakage_websites/ats_trace/');
const { FiltersEngine, Request } = require('@ghostery/adblocker');
const D='/home/user/atr_data/lists8/';
const L=['easylist','easyprivacy','peterlowe','fanboy_social','antiadblock','ubo_privacy','adguard_tracking','fanboy_annoyance'];
const E={}; for (const l of L) E[l]=FiltersEngine.parse(fs.readFileSync(D+l+'.txt','utf8'),{loadCosmeticFilters:false});
const dir='/home/user/atr_data/runs_v4/cdp/'; const files=fs.readdirSync(dir).filter(f=>f.endsWith('.json.gz')).sort().filter((_,i)=>i%20===0).slice(0,300);
let n=0, two=0, eight=0; const add={}; const sites={two:0,eight:0,n:0}; const newHosts={};
const tmap={xhr:'xhr',fetch:'fetch',script:'script',image:'image',stylesheet:'stylesheet',font:'font',media:'media',document:'sub_frame',ping:'ping',websocket:'websocket',other:'other'};
for (const f of files){ let v; try{ v=JSON.parse(zlib.gunzipSync(fs.readFileSync(dir+f))); }catch(e){continue;}
  const site=v.site||f.slice(0,-8); const reqs=(v.net||[]).filter(r=>r.ev==='req'&&r.type!=='Document'||r.ev==='req'&&r.url!==v.url); if(!reqs.length) continue; sites.n++; let s2=0,s8=0;
  for (const r of reqs){ const url=r.url||r.u; if(!/^https?:/.test(url||'')) continue; n++;
    const req=Request.fromRawDetails({url, sourceUrl:`https://${site}/`, type: tmap[(r.type||'').toLowerCase()]||'other'});
    const hit=L.filter(l=>E[l].match(req).match);
    const a=hit.includes('easylist')||hit.includes('easyprivacy');
    if(a){two++;s2++;} if(hit.length){eight++;s8++; if(!a){ for(const h of hit) add[h]=(add[h]||0)+1; let hn=''; try{hn=new URL(url).hostname;}catch(e){} newHosts[hn]=(newHosts[hn]||0)+1; } }
  }
  sites.two+=s2>0; sites.eight+=s8>0;
}
console.log(JSON.stringify({sites,n,two,eight,add,top:Object.entries(newHosts).sort((a,b)=>b[1]-a[1]).slice(0,25)}));
