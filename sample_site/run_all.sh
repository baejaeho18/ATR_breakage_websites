#!/bin/sh
# All conditions for the sample page, then one matrix. Output: sample_site/out/
cd "$(dirname "$0")" && H=$(pwd)
O=${SAMPLE_TMP:-/tmp/atr_sample_run}; rm -rf "$O"
node run.mjs --conds open,block
cd ../ats_trace
export SAMPLE_SITE=1 CRAWL_PROF_ROOT=$O/prof
X=Fingerprint2,clickLog,OnionWebMonitor,fathom,Matomo,advads,Fennec,ado,pa,pianoAnalytics
SAMPLE_NAME=stage2 SAMPLE_LABEL='2단계만 (가짜 응답)' NO_STUBS=1 node crawl.mjs --modes stub --sites $H/site.jsonl --out $O/a --shots $O/sa --workers 1 --settle 4000
SAMPLE_NAME=stage12 SAMPLE_LABEL='1·2단계' STUB_EXTRA=$X FAKE_V2=1 FP_STATIC=1 node crawl.mjs --modes stub --sites $H/site.jsonl --out $O/b --shots $O/sb --workers 1 --settle 4000
SAMPLE_NAME=remedy SAMPLE_LABEL=x REMEDY=1 STUB_EXTRA=$X FAKE_V2=1 FP_STATIC=1 node crawl.mjs --modes stub --sites $H/site.jsonl --out $O/c --shots $O/sc --workers 1 --settle 4000
SAMPLE_NAME=remedy_all SAMPLE_LABEL=x REMEDY=1 REMEDY_FAKEFIX=1 REMEDY_NAMES=1 STUB_EXTRA=$X FAKE_V2=1 FP_STATIC=1 node crawl.mjs --modes stub --sites $H/site.jsonl --out $O/d --shots $O/sd --workers 1 --settle 4000
SAMPLE_NAME=seq_all SAMPLE_LABEL=x REMEDY=1 REMEDY_SEQ=1 REMEDY_FAKEFIX=1 REMEDY_NAMES=1 STUB_EXTRA=$X FAKE_V2=1 FP_STATIC=1 node crawl.mjs --modes stub --sites $H/site.jsonl --out $O/e --shots $O/se --workers 1 --settle 4000
cd $H
for p in a:stage2 b:stage12 c:remedy d:remedy_all e:seq_all; do d=${p%%:*}; n=${p##*:}; cp $O/$d/sample_$n.json out/$n.json; cp $O/s$d/sample_stub_cards.png out/${n}_cards.png; cp $O/s$d/sample_stub_screen.png out/${n}_screen.png; done
node run.mjs --conds "" --extra open=out/open.json --extra block=out/block.json --extra stage2=out/stage2.json --extra stage12=out/stage12.json --extra remedy=out/remedy.json --extra remedy_all=out/remedy_all.json --extra seq_all=out/seq_all.json
