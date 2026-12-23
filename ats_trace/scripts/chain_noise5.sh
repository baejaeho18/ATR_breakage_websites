#!/bin/sh
# 2026-12-23: chain4 + P3 leak passes (a1, a2 = same profile, b1 = other profile) after P5.
A=/home/user/atr_data; C=/home/user/ATR_breakage_websites/ats_trace; R=/home/user/ATR_breakage_websites/reports/noise
while kill -0 20017 2>/dev/null; do sleep 30; done; echo REP1_DONE >> $A/rep.log
cd $C
python3 noise_step1.py --out $R/step1_rep1.json --md $R/step1_rep1.md --tiebreak $A/sites_rep2.jsonl >> $A/rep.log 2>&1
mkdir -p $A/runs_v4_rep2
CRAWL_PROF_ROOT=$A/prof_rep node crawl.mjs --modes block --sites $A/sites_rep2.jsonl --out $A/runs_v4_rep2 --shots $A/shots_v4_rep2 --workers 4 --settle 4000 >> $A/rep.log 2>&1
python3 noise_step1.py --rep2 $A/runs_v4_rep2 --out $R/step1.json --md $R/step1.md >> $A/rep.log 2>&1; echo REP2_DONE >> $A/rep.log
SLOTS=1 PRE_MAP=$A/pre_map.json CRAWL_PROF_ROOT=$A/prof_p5 node crawl.mjs --modes cdp,ext,shadow,pre0,pre --sites $A/sites_p5.jsonl --out $A/runs_p5 --shots $A/shots_p5 --workers 4 --settle 4000 >> $A/p5.log 2>&1; echo P5_DONE >> $A/p5.log
for P in a1 a2 b1; do IN=""; [ $P = a2 ] && IN="LEAK_IN=$A/p3_state_a1"; env LEAK=1 LEAK_STATE=$A/p3_state_$P $IN PRE_MAP=$A/pre_map.json CRAWL_PROF_ROOT=$A/prof_p3 node crawl.mjs --modes cdp,block,shadow,pre0 --sites $A/sites_p3.jsonl --out $A/runs_p3/$P --workers 4 --settle 4000 --probe 0 >> $A/p3.log 2>&1; done; echo P3_DONE >> $A/p3.log
CRAWL_PROF_ROOT=$A/prof_rekey node crawl.mjs --modes cdp,block,fixed,ext,shadow,stub,late --sites $A/sites_rekey_rest.jsonl --out $A/runs_v4_rekey --workers 4 --settle 4000 >> $A/rekey.log 2>&1; echo REKEY_DONE >> $A/rekey.log
SAVE_SRC=$A/predsrc CRAWL_PROF_ROOT=$A/prof_neg node crawl.mjs --modes cdp --sites $A/sites_neg2000.jsonl --out $A/runs_v4_neg --workers 4 --settle 4000 >> $A/neg.log 2>&1; echo NEG_DONE >> $A/neg.log
CRAWL_PROF_ROOT=$A/prof_hf xvfb-run -a node crawl.mjs --modes cdp,block,fixed,ext,shadow,stub,late --headful --sites $A/sites_headful_ok.jsonl --out $A/runs_v4_hf --shots $A/shots_v4_hf --workers 4 --settle 4000 --force >> $A/hf7.log 2>&1; echo HF7_DONE >> $A/hf7.log
