"""Hand labels for bucket-6 elements (all 191 looked at; rules below written from the full list)."""
import json, collections, re
o = json.load(open('reports/s1/l1_b6_elements.json'))
# element is provided by a third-party product on the block list; is that product itself ATS?
ATS_UI = [('popmechanic', 'Mindbox 마케팅 팝업'), ('fc-dns-link', 'Funding Choices CMP 링크'), ('fc-list-item', 'Funding Choices CMP'),
          ('onesignal', 'OneSignal 푸시 구독 종'), ('google-anno', 'Google 광고 주석'), ('ez-video', 'Ezoic 광고 동영상'), ('vjs-', 'Ezoic 광고 동영상'),
          ('adhesive', '고정 광고 닫기'), ('bn_interstitial', '전면 광고 닫기'), ('bn-wipe', '전면 광고 닫기'), ('erir', '광고 표시(ERID)'),
          ('vl-modal', '마케팅 모달'), ('drcc', '동의 오버레이'), ('es-nl', 'iPresso 뉴스레터 폼'), ('rt_pc_auto', 'Rtoaster 추천 위젯'),
          ('sbn-ext-affordance', '광고·추천 위젯 버튼'), ('brid-touch', 'Brid 광고 플레이어'), ('avp', 'AVPlayer 광고 플레이어')]
BENIGN_UI = [('gsc-', 'Google 맞춤 검색(사이트 검색창)'), ('gs_tti', 'Google 맞춤 검색(사이트 검색창)'), ('humany', '고객지원 채팅'),
             ('satisfi', '고객지원 채팅'), ('INDshortcut', '접근성 도구(EqualWeb)'), ('amazon-connect', '고객지원 채팅')]
def lab(x):
    k = x['key']; tag = k.split('|')[0]
    if x['kind'].startswith('z'): return 'Z 클릭 기록 없음', ''
    if tag in ('body', 'html'): return 'A 측정 착시: body/html 키에 ATS가 바꾼 class가 들어감', ''
    for p, n in ATS_UI:
        if p in k: return 'B ATS 제품 자체의 UI (사라지는 게 맞음)', n
    for p, n in BENIGN_UI:
        if p in k: return 'C 차단 목록에 걸린 제3자 기능 UI (복구해야 함)', n
    w = x['who']
    if re.search(r'6sc\.co|hs-analytics|googlesyndication', w): return 'D ATS 스크립트가 사이트 요소에 핸들러를 붙임', w.split('/')[2]
    return 'E 사이트 자체 UI가 안 그려지거나 핸들러가 안 붙음 (진짜 L1b)', ''
for x in o: x['lab'], x['what'] = lab(x)
rank = ['E', 'C', 'D', 'B', 'A', 'Z']
cases = collections.defaultdict(list)
for x in o: cases[x['site']].append(x)
per = collections.Counter(); ex = collections.defaultdict(list)
for s, xs in cases.items():
    best = min(xs, key=lambda x: rank.index(x['lab'][0]))
    per[best['lab']] += 1; ex[best['lab']].append(f"{s} `{best['key'][:40].strip()}` {best['what']}")
N = len(cases); f = lambda k: f'{k} / {N} ({100*k/N:.1f}%)'
L = ['# L1 원인 6 (에러 없음, 실제 코드는 복구) 149건 전수 확인', '',
     '방법: 라벨이 깨졌다고 한 요소(191개) 각각을 vanilla·block·stub·shadow 방문의 클릭 기록에서 찾아, 요소가 있었는지, 핸들러 수, 실행·throw, DOM 변화, 요청을 비교했다. 요소마다 무엇인지 클래스·id·핸들러 소유 스크립트로 판단했다. 사례는 가장 심각한 요소 기준(E>C>D>B>A>Z).', '',
     '| 판정 | cases | 예 |', '|---|---|---|']
for k in sorted(per, key=lambda k: rank.index(k[0])):
    L.append(f'| {k} | {f(per[k])} | ' + '; '.join(ex[k][:5]) + ' |')
el = collections.Counter(x['lab'] for x in o)
L += ['', '요소 단위: ' + ', '.join(f'{k[0]} {v}' for k, v in sorted(el.items())), '',
      '## 뜻',
      '- A는 breakage가 아니다. 요소를 "태그|id|class|텍스트" 키로 찾는데, ATS가 body에 class를 붙이므로(예: 테마·실험 class) 차단하면 키가 달라져 "요소 없음"으로 잡혔다. 라벨에서 body/html 키는 class를 빼고 다시 비교해야 한다.',
      '- B는 ATS 제품의 UI(광고, CMP, 푸시 종, 마케팅 팝업)다. 차단하면 사라지는 것이 맞으므로 복구 대상이 아니다. 의존 축에서는 L1이 아니라 X1(ATS가 곧 콘텐츠)이다.',
      '- C는 사이트 검색창(Google 맞춤 검색)·고객지원 채팅·접근성 도구처럼 기능 자체를 제3자가 제공하는데 목록에 걸린 경우다. X2(콘텐츠 허용)다. 차단 시 검색창이 사라지는 사례가 여기 있다.',
      '- E만 진짜 L1b(사이트 코드가 ATS 실행의 부수 효과에 기대어 UI를 그림)다.']
open('reports/s1/l1_b6.md', 'w').write('\n'.join(L) + '\n')
json.dump(o, open('reports/s1/l1_b6_elements.json', 'w'), indent=0, ensure_ascii=False)
print('\n'.join(L))
