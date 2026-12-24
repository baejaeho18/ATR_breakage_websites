#!/usr/bin/env python3
"""P0: what kinds of rules the 8 target filter lists contain, when each kind acts, and whether a
Chrome MV3 extension can apply it.

Rule kinds (one per line of a list):
  net_block / net_allow    request rule (and @@ exception), matched before the request is sent
  net_redirect             $redirect / $redirect-rule / $empty / $mp4: answer with a local surrogate
  net_modify               $csp $removeparam $removeheader $permissions $header $cookie: change URL/headers
  net_body                 $replace $jsonprune $hls $urltransform ...: rewrite the response body / URL by regex
  net_popup                $popup: close a new tab (tab API, not a request rule)
  hide                     ## element hiding with plain CSS, #@# exception
  hide_proc                procedural hiding (:has-text, :-abp-*, :upward, :xpath, :matches-*, :style, :remove ...)
  scriptlet                ##+js(...), #%#//scriptlet(...), #$# ABP snippets: script injected at document start
  js_inject                #%# raw JavaScript (AdGuard), not a named scriptlet
  css_inject               #$# AdGuard CSS injection
  html_filter              ##^ / $$ : remove nodes from the response HTML before parsing

MV3 column: 'dnr' static DNR rule; 'dnr*' DNR with limits noted; 'cs' content script / scripting API;
'no' not expressible in Chrome MV3.
"""
import collections, os, re, sys

D = sys.argv[1] if len(sys.argv) > 1 else '/home/user/atr_data/lists8'
OUT = sys.argv[2] if len(sys.argv) > 2 else '../reports/lists8/lists8.md'
LISTS = [('easylist.txt', 'EasyList'), ('easyprivacy.txt', 'EasyPrivacy'), ('peterlowe.txt', "Peter Lowe's"),
         ('fanboy_social.txt', "Fanboy's Social"), ('antiadblock.txt', 'Anti-Adblock Warning Removal'),
         ('ubo_privacy.txt', 'uBO Privacy'), ('adguard_tracking.txt', 'AdGuard Tracking'), ('fanboy_annoyance.txt', "Fanboy's Annoyance")]
KINDS = ['net_block', 'net_allow', 'net_redirect', 'net_modify', 'net_body', 'net_popup', 'hide', 'hide_proc', 'scriptlet', 'js_inject', 'css_inject', 'html_filter']
MV3 = {'net_block': 'dnr', 'net_allow': 'dnr', 'net_redirect': 'dnr*', 'net_modify': 'dnr*', 'net_body': 'no', 'net_popup': 'cs*',
       'hide': 'cs', 'hide_proc': 'cs', 'scriptlet': 'cs', 'js_inject': 'cs*', 'css_inject': 'cs', 'html_filter': 'no'}
WHEN = {'net_block': '요청 전', 'net_allow': '요청 전', 'net_redirect': '요청 전 (가짜 자원으로 대체)', 'net_modify': '요청 전송·응답 수신',
        'net_body': '응답 본문 수신 중', 'net_popup': '새 탭이 열릴 때', 'hide': '문서 시작 (CSS), 이후 DOM 생성마다',
        'hide_proc': 'DOM 변화마다 (JS)', 'scriptlet': '문서 시작, 페이지 스크립트 전', 'js_inject': '문서 시작, 페이지 스크립트 전',
        'css_inject': '문서 시작 (CSS)', 'html_filter': '응답 HTML 파싱 전'}
PROC = re.compile(r':has-text\(|:-abp-|:upward\(|:xpath\(|:matches-|:style\(|:remove\(|:contains\(|:min-text-length\(|:watch-attr\(|:others\(|:matches-css|:nth-ancestor\(|:if\(|:if-not\(|\[-ext-')
COSM = re.compile(r'(#@?\??#\^?|#@?%#|#@?\$\??#|\$@?\$)')
REDIR = {'redirect', 'redirect-rule', 'empty', 'mp4', 'rewrite'}
MOD = {'urlskip', 'csp', 'removeparam', 'queryprune', 'removeheader', 'permissions', 'header', 'cookie', 'referrerpolicy'}
BODY = {'replace', 'jsonprune', 'hls', 'urltransform', 'uritransform', 'xmlprune', 'replace-rule', 'ipaddress'}


def opts(line):
    """network options of a rule ('' if none); regex bodies /.../ may contain $"""
    if line.startswith('/') and line.rfind('/') > 0:
        j = line.rfind('/$')
        return line[j + 2:] if j > 0 else ''
    j = line.rfind('$')
    return line[j + 1:] if j > 0 else ''

def kind(l):
    m = COSM.search(l)
    if m and not l.startswith('@@') and not l.startswith('||') and not l.startswith('|'):
        sep, body = m.group(1), l[m.end():]
        if sep.endswith('^') or '$$' in sep or sep in ('$$', '$@$'): return 'html_filter'
        if '%' in sep: return 'scriptlet' if body.startswith('//scriptlet') else 'js_inject'
        if '$' in sep:  # ABP snippet (name args) or AdGuard CSS injection (selector { ... })
            return 'css_inject' if '{' in body else 'scriptlet'
        if body.startswith('+js('): return 'scriptlet'
        if body.startswith('^'): return 'html_filter'
        return 'hide_proc' if ('?' in sep or PROC.search(body)) else 'hide'
    o = {x.split('=')[0].lstrip('~') for x in opts(l).split(',') if x}
    if o & BODY: return 'net_body'
    if o & REDIR: return 'net_redirect'
    if o & MOD: return 'net_modify'
    if 'popup' in o: return 'net_popup'
    return 'net_allow' if l.startswith('@@') else 'net_block'

T = {}; OPT = collections.defaultdict(collections.Counter); REGEX = collections.Counter(); seen = {}
for f, name in LISTS:
    c = collections.Counter()
    for l in open(os.path.join(D, f), encoding='utf8', errors='replace'):
        l = l.strip()
        if not l or l[0] in '![' or l.startswith('#') and not COSM.search(l): continue
        k = kind(l); c[k] += 1; seen.setdefault(l, name)
        if k.startswith('net_'):
            for x in opts(l).split(','):
                if x: OPT[name][x.split('=')[0].lstrip('~')] += 1
            if l.lstrip('@').startswith('/') and re.search(r'/(\$|$)', l): REGEX[name] += 1
    T[name] = c

f = lambda k, n: f'{k:,} ({100*k/n:.1f}%)' if n else '0'
L = ['# P0: 필터 리스트 8종의 규칙 종류와 MV3 지원', '', f'Lists downloaded 2026-12-24 ({D}).', '',
     '## 리스트별 규칙 수', '', '| 리스트 | 전체 | 요청 규칙 | 요소 숨김 (일반 CSS) | 동적 요소 숨김 | 스크립트 주입 | HTML 필터 | 응답 본문 수정 |', '|---|---|---|---|---|---|---|---|']
tot = collections.Counter()
for _, name in LISTS:
    c = T[name]; n = sum(c.values()); tot.update(c)
    net = sum(c[k] for k in KINDS if k.startswith('net_') and k != 'net_body')
    L.append(f"| {name} | {n:,} | {f(net, n)} | {f(c['hide'] + c['css_inject'], n)} | {f(c['hide_proc'], n)} | {f(c['scriptlet'] + c['js_inject'], n)} | {f(c['html_filter'], n)} | {f(c['net_body'], n)} |")
n = sum(tot.values())
net = sum(tot[k] for k in KINDS if k.startswith('net_') and k != 'net_body')
L.append(f"| 합계 (중복 포함) | {n:,} | {f(net, n)} | {f(tot['hide'] + tot['css_inject'], n)} | {f(tot['hide_proc'], n)} | {f(tot['scriptlet'] + tot['js_inject'], n)} | {f(tot['html_filter'], n)} | {f(tot['net_body'], n)} |")
L += ['', f'- 중복을 뺀 규칙 수: {len(seen):,}.', '',
      '## 규칙 종류별 적용 시점과 Chrome MV3 지원', '', '| 종류 | 8종 합계 | 적용 시점 | MV3 |', '|---|---|---|---|']
for k in KINDS:
    L.append(f'| {k} | {f(tot[k], n)} | {WHEN[k]} | {MV3[k]} |')
L += ['', '- dnr: declarativeNetRequest 정적 규칙. dnr*: DNR로 되지만 제한이 있다(redirect는 extension에 든 고정 자원만, removeparam의 정규식 값·$cookie의 세부 조건은 근사).',
      '- cs: content script 또는 scripting API(MAIN world). cs*: raw JS 주입은 원격 코드 금지 정책 때문에 extension에 미리 포함된 코드만 된다. popup은 tabs API로 흉내 낸다.',
      '- no: Chrome MV3에서 표현 불가(응답 본문을 바꿀 수 없다).', '',
      '## 요청 규칙의 옵션 (리스트별 상위)', '']
for _, name in LISTS:
    L.append(f"- {name}: " + ', '.join(f'{k} {v:,}' for k, v in OPT[name].most_common(12)) + f' / 정규식 패턴 규칙 {REGEX[name]:,}')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))

# ---- DNR size: host-only rules with identical options merge into one rule (requestDomains list)
HOST = re.compile(r'^(@@)?\|\|([a-z0-9.-]+\.[a-z0-9-]+)\^?(\$(.*))?$', re.I)
HOST2 = re.compile(r'^([a-z0-9.-]+\.[a-z]{2,})(\$(.*))?$', re.I)   # AdGuard style: bare hostname
sig = set(); hosts = 0; pattern = 0; regex = 0; per = collections.Counter()
for l, name in seen.items():
    k = kind(l)
    if k not in ('net_block', 'net_allow', 'net_redirect', 'net_modify'): continue
    m = HOST.match(l) or HOST2.match(l)
    o = (m.group(4) if m and m.re is HOST else m.group(3) if m else None) or ''
    if m and 'domain=' not in o and 'from=' not in o and k in ('net_block', 'net_allow'):
        hosts += 1; sig.add((l.startswith('@@'), ','.join(sorted(o.split(',')))))
    elif l.lstrip('@').startswith('/') and re.search(r'/(\$|$)', l): regex += 1
    else: pattern += 1; per[name] += 1
L = open(OUT).read().rstrip('\n').split('\n')
L += ['', '## DNR 규칙 수 한도', '',
      f'- 중복을 뺀 요청 규칙(본문 수정·popup 제외) 중 호스트 이름만 있는 규칙: {hosts:,}. 옵션이 같은 것끼리 한 DNR 규칙의 requestDomains 목록으로 합치면 {len(sig):,}개가 된다.',
      f'- 경로·와일드카드가 있거나 domain= 조건이 달린 규칙(하나씩 DNR 규칙이 됨): {pattern:,}. 리스트별: ' + ', '.join(f'{k} {v:,}' for k, v in per.most_common()),
      f'- 정규식 규칙: {regex:,} (한도 1,000. RE2 문법으로 안 되는 것은 버려진다. 미확인).',
      f'- 합친 뒤 필요한 정적 규칙: 약 {len(sig) + pattern + regex:,}. Chrome 한도는 extension당 보장 30,000 + 공용 풀(전 extension 합계 최대 330,000).',
      '- 합치지 않으면 요청 규칙만 67만 개로 한도를 넘는다. AdGuard Tracking의 40만 개는 이메일 추적 호스트($image)라 합쳐진다.',
      '- domain= 조건이 같은 패턴 규칙을 더 합치는 최적화는 세지 않았다(상한 추정).']
open(OUT, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[-8:]))
