// Stage 3 patch input, built inside the visit from what the browser already holds (docs/pipeline_v8.md, section 4).
// One entry per problem type that is still present after the fixed remedies. Nothing here comes from an unblocked visit.
// Each entry: { type, input, chars, missing } - `missing` names the input fields that could not be filled.
const CAP = { code: 3000, html: 2000, list: 40 };

export async function buildPatchInput({ rec, cur, cdp, ev, pageUrl }) {
  const out = []; const srcs = new Map();
  // only what happened since the last (re)load of the page counts
  let since = 0; for (const n of rec.net) if (n.ev === 'req' && n.type === 'Document' && n.url === pageUrl && n.wall) since = n.wall * 1000;
  const exc = rec.exceptions.filter((e) => e.t >= since - 500);
  const fl = (await ev(() => (window.__atrFakeLog ? window.__atrFakeLog() : null))) || {}; const flog = fl.log || []; const ferrs = fl.errs || [];
  const src = async (id) => {
    if (!srcs.has(id)) { let t = ''; try { t = (await Promise.race([cdp.send('Debugger.getScriptSource', { scriptId: id }), new Promise((r) => setTimeout(() => r({}), 3000))])).scriptSource || ''; } catch (e) { t = ''; } srcs.set(id, t); }
    return srcs.get(id);
  };
  const top = (e) => (e.stack || []).find((f) => f.url && f.url !== '__ats_hooks__' && !f.async) || (e.url ? { url: e.url, line: e.line || 0, col: 0 } : null);
  const find = (f) => { const c = rec.scripts.filter((s) => s.url === f.url && (s.sl == null || s.url !== pageUrl || (s.sl <= f.line && f.line <= (s.lines ?? 1e9)))); return c[c.length - 1]; };
  // the code around a position: 20 lines either side, or 1,500 characters either side when the file is one long line
  const snip = async (f) => {
    if (!f) return null; const s = find(f); if (!s) return null; const t = await src(s.id); if (!t) return null;
    const lines = t.split('\n'); const li = Math.max(0, Math.min(lines.length - 1, f.line - (s.url === pageUrl ? (s.sl || 0) : 0)));
    if ((lines[li] || '').length > 400) { const c = f.col || 0; return { url: f.url.slice(0, 200), at: `${f.line}:${c}`, text: lines[li].slice(Math.max(0, c - 1500), c + 1500) }; }
    return { url: f.url.slice(0, 200), at: `${f.line}:${f.col || 0}`, text: lines.slice(Math.max(0, li - 20), li + 21).join('\n').slice(0, CAP.code) };
  };
  const uses = async (f, name) => { const s = f && find(f); const t = s ? await src(s.id) : ''; if (!t) return null; const re = new RegExp('.{0,80}\\b' + name.replace(/[$]/g, '\\$') + '\\b.{0,80}', 'g'); return (t.match(re) || []).slice(0, 10); };
  const path5 = (e) => (e.stack || []).filter((f) => !f.async).slice(0, 5).map((f) => `${f.fn || '(anonymous)'} @ ${(f.url || 'inline').slice(0, 120)}:${f.line}:${f.col}`);
  const faked = rec.blocked.filter((b) => b.action === 'fake' || !b.action);
  const initOf = new Map(); for (const n of rec.net) if (n.ev === 'req' && n.initiator) { const st = (n.initiator.stack || []).find((f) => f.url && f.url !== '__ats_hooks__'); initOf.set(n.url, { by: (st && st.url) || n.initiator.url || n.initiator.type, line: st ? st.line : n.initiator.line, method: n.method }); }
  const add = (type, input, missing) => out.push({ type, input, chars: JSON.stringify(input).length, missing });
  const used = new Set();

  // 1. a name that does not exist
  const seenN = new Set();
  for (const e of exc) {
    const m = /(?:ReferenceError: )?([A-Za-z_$][\w$]*) is not defined/.exec(e.text || ''); if (!m || seenN.has(m[1]) || seenN.size >= 3) continue;
    seenN.add(m[1]); used.add(e); const f = top(e); const code = await snip(f); const u = await uses(f, m[1]);
    add('없는 이름', { error: (e.text || '').split('\n')[0], name: m[1], call_path: path5(e), code, uses_of_name: u }, [!code && 'code', !u && 'uses_of_name'].filter(Boolean));
  }
  // 2. a fake object of the wrong shape: an error within 5 ms of touching a fake
  // (a) the message names a member of a fake name ("ado.refresh is not a function"), or (b) the fake touched last gave
  // back undefined / was used as text and the error followed within 5 ms
  let nS = 0; const fakeNames = new Set([...flog.map((x) => x.p.split(/[.(]/)[0]), ...(fl.replaced || []).map((r) => r.name)]);
  for (const fe of ferrs) {
    if (nS >= 3 || / is not defined/.test(fe.msg || '')) continue;
    const mm = /([A-Za-z_$][\w$]*)\.[A-Za-z_$][\w$]* is not a (?:function|constructor)/.exec(fe.msg || '');
    let root = mm && fakeNames.has(mm[1]) ? mm[1] : null;
    if (!root && fe.last && fe.last.dt <= 5 && /^(undef|prim|len)$/.test(fe.last.k)) root = fe.last.p.split(/[.(]/)[0];
    if (!root) continue; nS++;
    const e = exc.find((x) => !used.has(x) && (x.text || '').includes((fe.msg || '').replace(/^Uncaught /, '').slice(0, 60))); if (e) used.add(e);
    const f = e && top(e); const code = await snip(f); const rep = (fl.replaced || []).find((r) => r.name === root);
    add('모양 불일치', { error: fe.msg, fake_name: root, fake_touched_last: fe.last ? `${fe.last.k} ${fe.last.p}` : null, replaced_by_page: rep ? { now: rep.now, keys: rep.keys } : null, call_path: e ? path5(e) : null,
      fake_log: flog.filter((x) => x.p === root || x.p.startsWith(root + '.') || x.p.startsWith(root + '(')).slice(0, CAP.list).map((x) => `${x.k} ${x.p} x${x.n}${x.x ? ' (' + x.x + ')' : ''}`),
      code, faked_scripts: faked.filter((b) => b.type === 'script').slice(0, 15).map((b) => b.url.slice(0, 160)) }, [!code && 'code', !e && 'call_path'].filter(Boolean));
  }
  // 3. code failed while reading a fake response: the failing script also sent a data request that got a fake answer
  let nR = 0;
  for (const e of exc) {
    if (used.has(e) || nR >= 3) continue; const f = top(e); if (!f) continue;
    const seenU = new Set(); const reqs = faked.filter((b) => { const i = initOf.get(b.url) || {}; if (!/^(fetch|xhr)$/.test(b.type) || i.by !== f.url || seenU.has(b.url)) return false; if (f.url === pageUrl) { const sc = find(f); const l = i.line ?? -1; if (!sc || sc.sl == null || l < sc.sl || l > (sc.lines ?? -1)) return false; } /* inline code: same script block only */ seenU.add(b.url); return true; }); if (!reqs.length) continue;
    nR++; used.add(e); const code = await snip(f);
    add('가짜 응답을 읽다 실패', { error: (e.text || '').split('\n')[0], call_path: path5(e), requests: reqs.slice(0, 5).map((b) => ({ url: b.url.slice(0, 300), method: (initOf.get(b.url) || {}).method, type: b.type })), code }, [!code && 'code'].filter(Boolean));
  }
  // 4. a warning box that is still there after hiding
  if (cur && cur.wall_n > 0) {
    const dom = await ev(([cap, boxes]) => {
      const els = [...document.querySelectorAll('[data-atr-wall]')].filter((el) => !el.hasAttribute('data-atr-hide')).slice(0, 3);
      // boxes found by shape carry no mark: look them up again by id, or by tag and class
      for (const b of boxes) { if (els.length >= 3) break; let el = null; try { el = b.id ? document.getElementById(b.id) : [...document.getElementsByTagName(b.tag)].find((x) => String(x.className && x.className.baseVal !== undefined ? x.className.baseVal : x.className).slice(0, 80) === b.cls); } catch (e) { el = null; } if (el && !els.includes(el)) els.push(el); }
      const cs = (el) => { const s = getComputedStyle(el); return { overflow: s.overflowY, position: s.position, cls: String(el.className).slice(0, 120) }; };
      const blur = [...document.querySelectorAll('body *')].slice(0, 4000).filter((el) => { const s = getComputedStyle(el); return (s.filter && s.filter !== 'none' && /blur/.test(s.filter)) || (+s.opacity < 0.3 && el.getBoundingClientRect().height > innerHeight / 2); }).slice(0, 5).map((el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + '.' + String(el.className).slice(0, 60));
      return { who: els.map((el) => (window.__atrWho ? window.__atrWho(el) : null)), html: els.map((el) => el.outerHTML.slice(0, cap)), page: { html: cs(document.documentElement), body: document.body ? cs(document.body) : null }, blurred: blur };
    }, [CAP.html, cur.wall || []]);
    const ok = dom && !dom.err && !dom.timeout;
    add('경고창', { boxes: cur.wall, html: ok ? dom.html : null, page: ok ? dom.page : null, blurred: ok ? dom.blurred : null, inserted_by: ok ? await Promise.all(dom.who.map(async (w) => (w ? { ...w, code: w.line != null ? ((await snip({ url: w.url, line: w.line - 1, col: w.col - 1 })) || {}).text || null : null } : null))) : null,
      faked_requests: faked.slice(0, CAP.list).map((b) => ({ url: b.url.slice(0, 160), type: b.type, by: ((initOf.get(b.url) || {}).by || '').slice(0, 160) })) },
    [(!ok || !dom.who.some(Boolean)) && 'inserted_by', (!ok || !dom.html.length) && 'html'].filter(Boolean));
  }
  // 5. a blank or still-loading screen with no error to go on
  if (cur && cur.blank && !out.length) {
    const scr = await ev(() => ({ text_len: (document.body ? document.body.innerText : '').length, images: [...document.images].filter((i) => i.naturalWidth > 1).length, elements: document.getElementsByTagName('*').length, hidden_root: [document.documentElement, document.body].filter(Boolean).map((el) => { const s = getComputedStyle(el); return `${el.tagName.toLowerCase()} display=${s.display} visibility=${s.visibility} opacity=${s.opacity} class=${String(el.className).slice(0, 80)}`; }), top_children: document.body ? [...document.body.children].slice(0, 12).map((el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + ' ' + Math.round(el.getBoundingClientRect().height) + 'px') : [] }));
    add('신호는 있는데 유형을 모름', { faked_requests: faked.slice(0, CAP.list).map((b) => ({ url: b.url.slice(0, 160), type: b.type, by: ((initOf.get(b.url) || {}).by || '').slice(0, 160) })), console: (rec.console || []).slice(-20), other_errors: exc.filter((e) => !used.has(e)).slice(0, 5).map((e) => (e.text || '').split('\n')[0]), screen: scr && !scr.err ? scr : null }, [!(scr && !scr.err) && 'screen'].filter(Boolean));
  }
  return out;
}
