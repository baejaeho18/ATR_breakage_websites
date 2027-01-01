// Visit the sample page under several conditions and write, per condition, what each card did (works / broken and why)
// and what happened to each card's tracking requests; then one matrix (cards x conditions) as HTML and Markdown.
//   node sample_site/run.mjs [--out DIR] [--conds open,block,fake] [--extra name=path/to/result.json ...]
// Built-in conditions need no filter list: the page's ATS requests are the ones in manifest.mjs.
//   open  : every request is answered for real (no blocking)
//   block : ATS requests are aborted (plain blocking)
//   fake  : ATS requests get an empty response of the right kind (fake responses only, no fake API script)
// Other conditions (fake API script, remedies) come from the crawler: SAMPLE_SITE=1 node ats_trace/crawl.mjs ... writes
// the same result format next to its record; pass it with --extra.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { SITE, lookup, isAts, scOf, answer, GIF } from './manifest.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const readFile = (f) => fs.readFileSync(path.join(HERE, f));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const OUT = arg('--out', path.join(HERE, 'out'));
const CONDS = arg('--conds', 'open,block,fake').split(',').filter(Boolean);
const EXTRA = process.argv.map((a, i) => (a === '--extra' ? process.argv[i + 1] : null)).filter(Boolean);
const LABEL = { open: '차단 없음', block: '단순 차단', fake: '가짜 응답만', stage2: '2단계만 (가짜 응답)', stage12: '1·2단계', remedy: '1·2단계 + 기본 처치', remedy_all: '1·2단계 + 처치 전부 (새로고침 합침)', seq_all: '1·2단계 + 처치 전부 (처치마다 새로고침)' };

const EMPTY = (type) => (type === 'script' ? { status: 200, contentType: 'application/javascript', body: '' }
  : type === 'stylesheet' ? { status: 200, contentType: 'text/css', body: '' }
    : type === 'image' ? { status: 200, contentType: 'image/gif', body: GIF }
      : type === 'document' ? { status: 200, contentType: 'text/html', body: '<!doctype html><html><body></body></html>' }
        : { status: 200, contentType: 'application/json', body: '{}', headers: { 'access-control-allow-origin': '*' } });

// per-card tally of what happened to ATS requests: out (left the browser), fake, block; ids = left carrying the visitor id
export function tally(reqs) {
  const m = {};
  for (const r of reqs) { if (!r.ats || !r.sc) continue; const x = (m[r.sc] ||= { out: 0, fake: 0, block: 0, ids: 0 }); x[r.outcome]++; if (r.outcome === 'out' && /U-7f3a91/.test(r.url)) x.ids++; }
  return m;
}

async function visit(browser, cond) {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 } });
  const page = await ctx.newPage();
  const reqs = []; const exc = [];
  page.on('pageerror', (e) => exc.push(String(e.message).slice(0, 200)));
  await ctx.route('**/*', async (route) => {
    const r = route.request(); const u = r.url(); const ats = isAts(u);
    const rec = { url: u.slice(0, 300), type: r.resourceType(), ats, sc: scOf(u), outcome: 'out' };
    reqs.push(rec);
    if (ats && cond === 'block') { rec.outcome = 'block'; return route.abort('blockedbyclient'); }
    if (ats && cond === 'fake') { rec.outcome = 'fake'; return route.fulfill(EMPTY(r.resourceType())); }
    const a = answer(u, readFile);
    if (!a) { rec.outcome = 'block'; return route.abort(); } // nothing outside the table ever reaches the network
    return route.fulfill(a);
  });
  await page.goto(`https://${SITE}/`, { waitUntil: 'load', timeout: 30000 }).catch(() => null);
  await page.waitForTimeout(3000);
  await page.evaluate(() => window.S && window.S.runActs());
  await page.waitForTimeout(1500);
  fs.mkdirSync(OUT, { recursive: true });
  await page.screenshot({ path: path.join(OUT, `${cond}_screen.png`) }); // what the user sees (walls cover the page)
  const cards = await page.evaluate(([m, c]) => window.S.annotate(m, c), [tally(reqs), LABEL[cond] || cond]);
  await page.screenshot({ path: path.join(OUT, `${cond}_cards.png`), fullPage: true }); // every card with its verdict and requests
  await ctx.close();
  const res = { cond, label: LABEL[cond] || cond, cards, reqs, exceptions: exc };
  fs.writeFileSync(path.join(OUT, `${cond}.json`), JSON.stringify(res, null, 1));
  return res;
}

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
export function matrix(results) {
  const base = results[0].cards; const T = results.map((r) => tally(r.reqs));
  const GN = { A: '이름·모양을 직접 씀', B: '불러 줘야 진행', C: '탐지', D: '응답 내용을 읽음', E: '규칙에 걸리는 필수 파일', F: '기능을 대신 실어 줌', Z: '비교용' };
  const cell = (r, i, id) => { const c = r.cards.find((x) => x.id === id); const t = T[i][id] || { out: 0, fake: 0, block: 0, ids: 0 }; return { c, t }; };
  // Markdown
  let md = `| 칸 | 유형 | 코드 패턴 | 로드 | ${results.map((r) => r.label).join(' | ')} |\n|---|---|---|---|${results.map(() => '---').join('|')}|\n`;
  for (const b of base) md += `| ${b.id} | ${b.t} | \`${b.code.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\|/g, '\\|')}\` | ${b.load.replace(/&lt;/g, '<').replace(/&gt;/g, '>')} | ${results.map((r, i) => { const { c, t } = cell(r, i, b.id); return `${c.state === 'ok' ? '정상' : '깨짐: ' + c.why} (나감 ${t.out}, ID ${t.ids})`; }).join(' | ')} |\n`;
  md += `| **합계** | | | | ${results.map((r, i) => { const n = r.cards.length; const bad = r.cards.filter((c) => c.state !== 'ok').length; const out = Object.values(T[i]).reduce((a, x) => a + x.out, 0); const ids = Object.values(T[i]).reduce((a, x) => a + x.ids, 0); return `깨짐 ${bad}/${n} (${(100 * bad / n).toFixed(1)}%), ATS 요청 나감 ${out}건, ID 실림 ${ids}건`; }).join(' | ')} |\n`;
  // HTML
  let h = `<!doctype html><meta charset="utf-8"><title>샘플 사이트 결과표</title><style>body{font:13px/1.45 system-ui,sans-serif;margin:20px;color:#1b1f24}table{border-collapse:collapse;width:100%}th,td{border:1px solid #d9dce1;padding:5px 7px;vertical-align:top;text-align:left}th{background:#f1f3f5;position:sticky;top:0}code{background:#f1f3f5;font-size:11px;padding:0 3px}.ok{background:#e6f4ea}.broken{background:#fde8e8}.t{font-size:11px;color:#364fc7}.g td{background:#1b1f24;color:#fff;font-weight:600}.s{font-size:11px;color:#495057}</style><h1 style="font-size:18px">샘플 사이트: 유형 × 조건</h1><p class="s">칸마다 상태(정상/깨짐과 이유)와 그 칸의 ATS 요청이 어떻게 됐는지(나감 / 가짜 응답 / 막힘, 방문자 ID가 실려 나간 수)를 적었다.</p><table><tr><th>칸</th><th>유형</th><th>증상 (차단 시)</th><th>코드 패턴</th><th>연계</th><th>로드</th><th>전송</th>${results.map((r) => `<th>${esc(r.label)}</th>`).join('')}</tr>`;
  let g = '';
  for (const b of base) {
    if (b.group !== g) { g = b.group; h += `<tr class="g"><td colspan="${7 + results.length}">${g}. ${GN[g] || ''}</td></tr>`; }
    h += `<tr><td>${b.id}</td><td>${b.t}</td><td>${b.sym}</td><td><code>${b.code}</code></td><td>${b.dep}</td><td>${b.load}</td><td>${b.send}</td>${results.map((r, i) => { const { c, t } = cell(r, i, b.id); return `<td class="${c.state}"><b>${c.state === 'ok' ? '정상' : '깨짐'}</b>${c.why ? '<br>' + esc(c.why) : ''}<div class="t">나감 ${t.out} · 가짜 ${t.fake} · 막힘 ${t.block} · ID ${t.ids}</div></td>`; }).join('')}</tr>`;
  }
  h += `<tr><th colspan="7">합계</th>${results.map((r, i) => { const n = r.cards.length; const bad = r.cards.filter((c) => c.state !== 'ok').length; const out = Object.values(T[i]).reduce((a, x) => a + x.out, 0); const ids = Object.values(T[i]).reduce((a, x) => a + x.ids, 0); return `<th>깨짐 ${bad}/${n} (${(100 * bad / n).toFixed(1)}%)<br>ATS 요청 나감 ${out}건<br>ID 실림 ${ids}건</th>`; }).join('')}</tr></table>`;
  return { md, html: h };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const results = [];
  if (CONDS.length) {
    const { chromium } = createRequire(import.meta.url)('playwright');
    const browser = await chromium.launch();
    for (const c of CONDS) results.push(await visit(browser, c));
    await browser.close();
  }
  for (const e of EXTRA) { const [name, p] = e.includes('=') ? e.split('=') : [path.basename(e, '.json'), e]; const r = JSON.parse(fs.readFileSync(p, 'utf8')); r.cond = name; r.label = LABEL[name] || name; results.push(r); }
  const { md, html } = matrix(results);
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, 'matrix.md'), md); fs.writeFileSync(path.join(OUT, 'matrix.html'), html);
  for (const r of results) { const bad = r.cards.filter((c) => c.state !== 'ok'); console.log(`${r.label}: 깨짐 ${bad.length}/${r.cards.length} [${bad.map((c) => c.id).join(' ')}] 예외 ${(r.exceptions || []).length}`); }
}
