// Every file the sample page can request, keyed by origin + path (the query string is ignored when matching).
// fp: the page's own domain. listed: an own-domain file whose path filter lists match. Everything else is a mock of an
// advertising / tracking service served under that service's real host name, so filter lists match it. Nothing here
// touches the real network: the runner answers every request from this table.
export const SITE = 'atr-sample.test';
const O = `https://${SITE}`;

// what every mock tracker does first: read the visitor id cookie and send it to its own collector
const BEACON = (host) => `(function(){try{var me=document.currentScript&&document.currentScript.src||'';var sc=(me.match(/[?&]sc=([a-z0-9]+)/)||[])[1]||'na';var u=(document.cookie.match(/uid=([^;]+)/)||[])[1]||'none';new Image().src='https://${host}/collect?sc='+sc+'&uid='+u+'&page='+encodeURIComponent(location.pathname);}catch(e){}})();`;

const svg = (label, bg = '#4a6fa5') => `<svg xmlns="http://www.w3.org/2000/svg" width="240" height="120"><rect width="240" height="120" fill="${bg}"/><text x="120" y="66" font-size="18" fill="#fff" text-anchor="middle" font-family="sans-serif">${label}</text></svg>`;

export const FILES = [
  // ---- the page's own files
  { url: `${O}/`, type: 'document', fp: true, file: 'index.html' },
  { url: `${O}/img/p1.svg`, type: 'image', fp: true, body: svg('사진 1') },
  { url: `${O}/img/p2.svg`, type: 'image', fp: true, body: svg('사진 2', '#6a994e') },
  { url: `${O}/img/p3.svg`, type: 'image', fp: true, body: svg('사진 3', '#bc4749') },
  { url: `${O}/js/lazyload.js`, type: 'script', fp: true, body: `document.querySelectorAll('img[data-src]').forEach(function(i){i.src=i.getAttribute('data-src');i.removeAttribute('data-src');});` },
  { url: `${O}/assets/ads/banner-layout.css`, type: 'stylesheet', fp: true, listed: true, sc: 'e01', body: `#e01-box{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px}#e01-box div{background:#e9ecef;padding:10px;border-radius:6px;text-align:center}` },
  { url: `${O}/banner_ads/menu.js`, type: 'script', fp: true, listed: true, sc: 'e01', body: `window.siteMenu=['홈','뉴스','스포츠'];` },

  // ---- Google Analytics (analytics.js)
  { url: 'https://www.google-analytics.com/analytics.js', type: 'script', body: `${BEACON('www.google-analytics.com')}
(function(){var q=(window.ga&&Array.isArray(window.ga.q)&&window.ga.q)||[];function ga(){var a=[].slice.call(arguments);new Image().src='https://www.google-analytics.com/collect?sc=hit&t='+encodeURIComponent(a[1]||'');for(var i=0;i<a.length;i++){if(a[i]&&typeof a[i].hitCallback==='function'){setTimeout(a[i].hitCallback,50);}}}
ga.getAll=function(){return[{get:function(k){return k==='clientId'?'GA1.2.555.777':undefined;}}];};ga.loaded=true;window.ga=ga;q.forEach(function(a){ga.apply(null,a);});})();` },
  // ---- gtag.js / tag manager
  { url: 'https://www.googletagmanager.com/gtag/js', type: 'script', body: `${BEACON('www.google-analytics.com')}
(function(){window.dataLayer=window.dataLayer||[];window.gtag=function(){var a=arguments;window.dataLayer.push(a);var o=a[2];if(o&&typeof o.event_callback==='function')setTimeout(o.event_callback,50);};})();` },
  { url: 'https://www.googletagmanager.com/gtm.js', type: 'script', body: `${BEACON('www.google-analytics.com')}
(function(){window.google_tag_manager={loaded:true};var s=document.createElement('script');s.src='/js/lazyload.js';document.head.appendChild(s);})();` },
  // ---- Google Publisher Tag
  { url: 'https://securepubads.g.doubleclick.net/tag/js/gpt.js', type: 'script', body: `${BEACON('securepubads.g.doubleclick.net')}
(function(){var g=window.googletag=window.googletag||{};var q=Array.isArray(g.cmd)?g.cmd:[];var pa={enableSingleRequest:function(){},refresh:function(){},getSlots:function(){return[];},addEventListener:function(){},setTargeting:function(){return pa;}};
g.pubads=function(){return pa;};g.defineSlot=function(p,s,id){var sl={addService:function(){return sl;},setTargeting:function(){return sl;},getSlotElementId:function(){return id;}};return sl;};g.enableServices=function(){};
g.display=function(id){var e=document.getElementById(id);if(e){e.style.cssText='height:60px;background:#ffe8a1;display:flex;align-items:center;justify-content:center;font-size:12px';e.textContent='광고';}};
g.apiReady=true;g.cmd={push:function(f){try{f();}catch(e){setTimeout(function(){throw e;});}}};q.forEach(function(f){g.cmd.push(f);});})();` },
  // ---- AdSense
  { url: 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js', type: 'script', body: `${BEACON('pagead2.googlesyndication.com')}
(function(){var q=window.adsbygoogle||[];function fill(){document.querySelectorAll('ins.adsbygoogle:not([data-done])').forEach(function(i){i.setAttribute('data-done','1');i.style.cssText='display:block;height:60px;background:#ffe8a1;text-align:center;line-height:60px;font-size:12px';i.textContent='광고';});}
window.adsbygoogle={loaded:true,push:function(){fill();}};if(Array.isArray(q)&&q.length)fill();})();` },
  { url: 'https://tpc.googlesyndication.com/simgad/sample.svg', type: 'image', sc: 'e04', body: svg('대표 이미지', '#7b2cbf') },
  { url: 'https://googleads.g.doubleclick.net/pagead/ads', type: 'document', body: `<!doctype html><body style="margin:0;background:#ffe8a1;font:12px sans-serif">광고 프레임<script>var sc=(location.search.match(/sc=([a-z0-9]+)/)||[])[1];new Image().src='https://googleads.g.doubleclick.net/collect?sc='+sc+'&frame=1';parent.postMessage({sample:sc,h:80},'*');</script></body>` },
  // ---- IMA (video ads)
  { url: 'https://imasdk.googleapis.com/js/sdkloader/ima3.js', type: 'script', body: `${BEACON('imasdk.googleapis.com')}
(function(){var g=window.google=window.google||{};function Em(){this.h={};}Em.prototype.addEventListener=function(t,f){(this.h[t]=this.h[t]||[]).push(f);};Em.prototype.fire=function(t,e){(this.h[t]||[]).forEach(function(f){f(e);});};
function Mgr(){Em.call(this);}Mgr.prototype=Object.create(Em.prototype);Mgr.prototype.init=function(){};Mgr.prototype.start=function(){var m=this;setTimeout(function(){m.fire('allAdsCompleted',{});},300);};
function Loader(){Em.call(this);}Loader.prototype=Object.create(Em.prototype);Loader.prototype.requestAds=function(){var l=this;setTimeout(function(){var m=new Mgr();l.fire('adsManagerLoaded',{getAdsManager:function(){return m;}});},200);};
g.ima={AdDisplayContainer:function(){this.initialize=function(){};},AdsLoader:Loader,AdsRequest:function(){},AdsManagerLoadedEvent:{Type:{ADS_MANAGER_LOADED:'adsManagerLoaded'}},AdEvent:{Type:{ALL_ADS_COMPLETED:'allAdsCompleted'}},AdErrorEvent:{Type:{AD_ERROR:'adError'}},ViewMode:{NORMAL:'normal'}};})();` },
  // ---- a tracker whose global name is in no fake-API list
  { url: 'https://mc.yandex.ru/metrika/tag.js', type: 'script', body: `${BEACON('mc.yandex.ru')}
window.SampleMetrika={hit:function(p){new Image().src='https://mc.yandex.ru/collect?sc=hit&p='+encodeURIComponent(p);}};` },
  // ---- Piano Analytics (promise-returning API)
  { url: 'https://tag.aticdn.net/piano-analytics.js', type: 'script', body: `${BEACON('tag.aticdn.net')}
window.pianoAnalytics={getVisitorId:function(){return Promise.resolve('pa-1234-5678');},sendEvent:function(){}};` },
  // ---- AdOcean (extends an object the page created)
  { url: 'https://iqs.adocean.pl/files/js/ado.js', type: 'script', body: `${BEACON('iqs.adocean.pl')}
(function(){var a=window.ado=window.ado||{};a.master=function(){};a.slave=function(){};a.refresh=function(){};a.config=function(){};})();` },
  // ---- consent manager
  { url: 'https://secure.quantserve.com/choice/sample/choice.js', type: 'script', body: `${BEACON('secure.quantserve.com')}
window.__tcfapi=function(cmd,v,cb){if(cmd==='addEventListener'||cmd==='getTCData')setTimeout(function(){cb({eventStatus:'tcloaded',gdprApplies:true,tcString:'CPsample'},true);},100);};` },
  // ---- Cxense (recommendation lists)
  { url: 'https://cdn.cxense.com/cx.js', type: 'script', body: `${BEACON('scomcluster.cxense.com')}
(function(){var cX=window.cX=window.cX||{};cX.CCE=cX.CCE||{};var q=Array.isArray(cX.CCE.callQueue)?cX.CCE.callQueue:[];function run(c){if(c[0]!=='run')return;var o=c[1];fetch('https://api.cxense.com/public/widget/data?sc=f02&w='+o.widgetId).then(function(r){return r.json();}).then(function(d){var t=document.getElementById(o.targetElementId);if(t)t.innerHTML=d.items.map(function(i){return '<li><a href="'+i.url+'">'+i.title+'</a></li>';}).join('');});}
cX.CCE.callQueue={push:run};cX.callQueue={push:function(){}};q.forEach(run);})();` },
  { url: 'https://api.cxense.com/public/widget/data', type: 'fetch', ctype: 'application/json', body: JSON.stringify({ items: [{ title: '추천 기사 1', url: '/a/1' }, { title: '추천 기사 2', url: '/a/2' }, { title: '추천 기사 3', url: '/a/3' }, { title: '추천 기사 4', url: '/a/4' }] }) },
  // ---- Taboola host serving the page's layout files
  { url: 'https://cdn.taboola.com/libtrc/static/base.css', type: 'stylesheet', body: `#e02-box{display:flex;gap:8px;--e02:1}#e02-box div{flex:1;background:#1d3557;color:#fff;padding:14px;border-radius:12px;text-align:center}` },
  { url: 'https://cdn.taboola.com/libtrc/static/theme.css', type: 'stylesheet', body: `#e02-box div{font-weight:700}.e02-note{color:#1d3557}` },
  { url: 'https://cdn.taboola.com/libtrc/static/reveal.css', type: 'stylesheet', body: `#e03-box{--e03:1;background:#2a9d8f;color:#fff;padding:14px;border-radius:12px}#e03-box .reveal{opacity:0;transition:opacity .2s}#e03-box .reveal.on{opacity:1}` },
  { url: 'https://cdn.taboola.com/libtrc/static/reveal.js', type: 'script', body: `${BEACON('trc.taboola.com')}
document.querySelectorAll('.reveal').forEach(function(e){e.classList.add('on');});` },
  { url: 'https://trc.taboola.com/sample/notify', type: 'xhr', ctype: 'application/json', body: JSON.stringify({ html: '<b>읽지 않은 알림 {n}건</b>' }) },
  // ---- Facebook pixel (image)
  { url: 'https://www.facebook.com/tr', type: 'image', body: svg('px') },
  // ---- Hotjar: one tracker loads a second host that defines what the page waits for
  { url: 'https://static.hotjar.com/c/hotjar-1.js', type: 'script', body: `${BEACON('in.hotjar.com')}
(function(){var s=document.createElement('script');s.src='https://script.hotjar.com/modules.js?sc=f03';document.head.appendChild(s);})();` },
  { url: 'https://script.hotjar.com/modules.js', type: 'script', body: `window.hj=window.hj||function(){};if(typeof window.onHjReady==='function')window.onHjReady();` },
  // ---- Amplitude as an ES module
  { url: 'https://cdn.amplitude.com/libs/amplitude-8.esm.js', type: 'script', body: `export function track(n){new Image().src='https://api2.amplitude.com/collect?sc=g01&e='+encodeURIComponent(n);}` },
];

// collectors: any other request to one of these hosts is a tracking transmission (answered with an empty image)
export const ATS_HOSTS = ['www.google-analytics.com', 'www.googletagmanager.com', 'securepubads.g.doubleclick.net', 'googleads.g.doubleclick.net', 'pagead2.googlesyndication.com', 'tpc.googlesyndication.com', 'imasdk.googleapis.com', 'mc.yandex.ru', 'tag.aticdn.net', 'iqs.adocean.pl', 'secure.quantserve.com', 'cdn.cxense.com', 'api.cxense.com', 'scomcluster.cxense.com', 'cdn.taboola.com', 'trc.taboola.com', 'www.facebook.com', 'static.hotjar.com', 'script.hotjar.com', 'in.hotjar.com', 'cdn.amplitude.com', 'api2.amplitude.com'];

const key = (u) => { try { const x = new URL(u); return x.origin + x.pathname; } catch (e) { return u; } };
const MAP = new Map(FILES.map((f) => [key(f.url), f]));
export const lookup = (u) => MAP.get(key(u)) || null;
export const isAts = (u) => { try { const x = new URL(u); if (x.hostname === SITE) { const f = lookup(u); return !!(f && f.listed); } return ATS_HOSTS.includes(x.hostname); } catch (e) { return false; } };
export const scOf = (u) => { const m = /[?&]sc=([a-z0-9]+)/.exec(u); if (m) return m[1]; const f = lookup(u); return (f && f.sc) || null; };
const CT = { document: 'text/html; charset=utf-8', script: 'application/javascript; charset=utf-8', stylesheet: 'text/css; charset=utf-8', image: 'image/svg+xml' };
export const GIF = Buffer.from('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7', 'base64');
// the real answer for a request (used when it is allowed through)
export function answer(u, readFile) {
  const f = lookup(u);
  if (!f) return isAts(u) ? { status: 200, contentType: 'image/gif', body: GIF } : null;
  const body = f.file ? readFile(f.file) : f.body;
  return { status: 200, contentType: f.ctype || CT[f.type] || 'text/plain', body, headers: { 'access-control-allow-origin': '*' } };
}
