// Stage 3, fixed remedies (no LLM), all within the visit that shows the sign:
//   wall   -> hide the warning element and its backdrop, unlock scrolling, clear blur; re-applied for late re-inserts
//   name   -> a name the page uses was never defined ("X is not defined"): store it for this tab and reload once,
//             the fake API script then defines it before any page code runs
// REM_CHECK returns the signs; REM_WALL applies the wall remedy and returns what it touched.
export const WALL_TXT = "ad[\\s\\-_]?block|ads?[\\s\\-]?blocker|adblocker|block(ing|ed)? ads|disable .{0,30}(ad|block)|turn off .{0,30}(ad|block)|whitelist|allow ads|광고\\s*차단|애드\\s*블록|広告ブロック|アドブロック|广告拦截|廣告攔截|去广告|bloqueador|bloqueur|blocco (degli )?annunci|werbeblocker|adblok|блокировщик|блокиратор|reklam engelle|chặn quảng cáo|مانع ال[إا]علانات|حاجب ال[إا]علانات|pemblokir iklan|antireklam|reklamblok";
export const REM_CHECK = (txt) => {
  const TXT = new RegExp(txt, 'i'); const W = innerWidth, H = innerHeight;
  const de = document.documentElement, body = document.body; if (!body) return { wall: [], blank: true, lock: false, text_len: 0 };
  const hs = getComputedStyle(de), bs = getComputedStyle(body);
  const lock = /hidden|clip/.test(hs.overflowY) || /hidden|clip/.test(bs.overflowY) || bs.position === 'fixed';
  const wall = []; const all = body.getElementsByTagName('*'); const N = Math.min(all.length, 8000);
  // candidates: the first 8000 elements plus whatever is on top at five viewport points (with ancestors):
  // on large pages a wall appended at the end of the body is beyond the first 8000
  const cand = new Set(); for (let i = 0; i < N; i++) cand.add(all[i]);
  for (const [px, py] of [[0.5, 0.5], [0.5, 0.3], [0.5, 0.7], [0.3, 0.5], [0.7, 0.5]]) for (let e = document.elementFromPoint(px * W, py * H); e && e !== body && e !== de; e = e.parentElement) cand.add(e);
  for (const el of cand) {
    const s = getComputedStyle(el);
    if (s.position !== 'fixed' && s.position !== 'sticky' && s.position !== 'absolute') continue;
    if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) continue;
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    const a = (Math.max(0, Math.min(r.right, W) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, H) - Math.max(r.top, 0))) / (W * H);
    if (a < 0.05) continue;
    const z = parseInt(s.zIndex, 10) || 0; const t = (el.innerText || '').trim();
    const fixed = s.position !== 'absolute';
    let modal = false; try { modal = el.tagName === 'DIALOG' && el.matches(':modal'); } catch (e) { /* ignore */ }
    const byText = TXT.test(t.slice(0, 600)) && t.length < 3000 && (fixed || z >= 100 || modal);
    const byGeo = fixed && a >= 0.5 && z >= 100 && lock;
    if (byText || byGeo) { /* only the text rule is hidden: the shape rule alone also matches consent, age and login dialogs */ if (byText) el.setAttribute('data-atr-wall', 'text'); wall.push({ tag: el.tagName.toLowerCase(), id: el.id.slice(0, 40), cls: String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className).slice(0, 80), area: +a.toFixed(2), z, by: byText ? 'text' : 'geo', text: t.slice(0, 100) }); }
  }
  let blank = 0; for (let y = 0; y < 8; y++) for (let x = 0; x < 12; x++) { const el = document.elementFromPoint((x + 0.5) * W / 12, (y + 0.5) * H / 8); if (!el || el === body || el === de) blank++; }
  const tl = (body.innerText || '').length;
  return { wall: wall.slice(0, 10), wall_n: wall.length, lock, blank: blank / 96 >= 0.9 || tl === 0, blank_ratio: +(blank / 96).toFixed(2), text_len: tl };
};
export const REM_WALL = () => {
  if (!document.getElementById('atr-remedy-css')) {
    const st = document.createElement('style'); st.id = 'atr-remedy-css';
    st.textContent = '[data-atr-hide]{display:none!important}html[data-atr-unlock],html[data-atr-unlock] body{overflow:auto!important;position:static!important;height:auto!important}[data-atr-unblur]{filter:none!important;-webkit-filter:none!important;pointer-events:auto!important;user-select:auto!important}';
    (document.head || document.documentElement).appendChild(st);
  }
  const W = innerWidth, H = innerHeight; const o = { hidden: 0, backdrop: 0, unblur: 0 };
  const walls = [...document.querySelectorAll('[data-atr-wall]')].filter((e) => !e.hasAttribute('data-atr-hide') || getComputedStyle(e).display !== 'none');
  let zmin = Infinity;
  for (const el of walls) { el.setAttribute('data-atr-hide', '1'); el.style.setProperty('display', 'none', 'important'); if (el.tagName === 'DIALOG') { try { el.close(); } catch (e) { /* ignore */ } } o.hidden++; zmin = Math.min(zmin, parseInt(getComputedStyle(el).zIndex, 10) || 0); }
  if (!walls.length && !document.querySelector('[data-atr-hide]')) return o;
  // backdrop: a near full-screen fixed layer with almost no text of its own
  for (const el of document.body.getElementsByTagName('*')) {
    const s = getComputedStyle(el);
    if (s.filter && /blur/.test(s.filter)) { el.setAttribute('data-atr-unblur', '1'); o.unblur++; continue; }
    if (s.position !== 'fixed' || s.display === 'none' || el.hasAttribute('data-atr-hide')) continue;
    const r = el.getBoundingClientRect();
    if (r.width >= 0.9 * W && r.height >= 0.9 * H && (el.innerText || '').trim().length < 20 && (parseInt(s.zIndex, 10) || 0) >= 1) { el.setAttribute('data-atr-hide', 'backdrop'); o.backdrop++; }
  }
  document.documentElement.setAttribute('data-atr-unlock', '1');
  return o;
};
// names that belong to ordinary libraries, never defined as a fake
export const NOT_ATS = /^(\$|jQuery|_|React|ReactDOM|Vue|angular|moment|require|define|module|exports|process|global|Swiper|bootstrap|axios|Promise|Symbol|Map|Set|fetch)$/;
export function missingNames(exceptions, since = 0) {
  const out = new Set();
  for (const e of exceptions) { if (e.t < since) continue; const m = /(?:ReferenceError: )?([A-Za-z_$][\w$]*) is not defined/.exec(e.text || ''); if (m && !NOT_ATS.test(m[1])) out.add(m[1]); }
  return [...out].slice(0, 20);
}
