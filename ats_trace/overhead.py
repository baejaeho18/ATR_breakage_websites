import json,gzip,os,random,statistics as st
random.seed(3)
E=[json.loads(l)['site'] for l in open('an_v4/eval.jsonl')]; random.shuffle(E); E=E[:400]
M=['cdp','block','shadow','stub']
vals={m:{'fcp':[],'lcp':[],'load':[]} for m in M}; paired={'fcp':[], 'load':[]}
for s in E:
    v={}
    for m in M:
        try: v[m]=json.load(gzip.open(f'runs_v4/{m}/{s}.json.gz'))
        except Exception: pass
    if len(v)<4: continue
    def g(m,k):
        x=v[m]
        if k=='load': return (x.get('nav') or {}).get('load_ms')
        return ((x.get('state') or {}).get('settle') or {}).get('perf',{}).get(k) if isinstance(((x.get('state') or {}).get('settle') or {}).get('perf'),dict) else None
    for m in M:
        for k in vals[m]:
            y=g(m,k)
            if isinstance(y,(int,float)): vals[m][k].append(y)
    for k in paired:
        a,b=g('block',k),g('shadow',k)
        if isinstance(a,(int,float)) and isinstance(b,(int,float)): paired[k].append(b-a)
for m in M: print(m, {k:(len(x), round(st.median(x))) for k,x in vals[m].items() if x})
for k,x in paired.items():
    x.sort(); print('shadow - block',k,'n',len(x),'median',round(st.median(x)),'p75',round(x[int(.75*len(x))]),'p90',round(x[int(.9*len(x))]))
