#!/bin/bash
# chain 6 (2026-12-24): 8-list re-measurement first, then the steps the container restart cut off
A=/home/user/atr_data; cd /home/user/ATR_breakage_websites/ats_trace
SLOTS=1 CRAWL_PROF_ROOT=$A/prof_l8 node crawl.mjs --modes cdp,ext,block,block8,fixed8 --sites $A/sites_p5.jsonl --out $A/runs_l8 --shots $A/shots_l8 --workers 4 --settle 4000 >> $A/l8.log 2>&1; echo L8_DONE >> $A/l8.log
for P in a1 a2 b1; do IN=""; [ $P = a2 ] && IN="LEAK_IN=$A/p3_state_a1"; env LEAK=1 LEAK_STATE=$A/p3_state_$P $IN PRE_MAP=$A/pre_map.json CRAWL_PROF_ROOT=$A/prof_p3 node crawl.mjs --modes cdp,block,shadow,pre0 --sites $A/sites_p3.jsonl --out $A/runs_p3/$P --workers 4 --settle 4000 --probe 0 >> $A/p3.log 2>&1; done; echo P3_DONE >> $A/p3.log
CRAWL_PROF_ROOT=$A/prof_rekey node crawl.mjs --modes cdp,block,fixed,ext,shadow,stub,late --sites $A/sites_rekey_rest.jsonl --out $A/runs_v4_rekey --workers 4 --settle 4000 >> $A/rekey.log 2>&1; echo REKEY_DONE >> $A/rekey.log
SAVE_SRC=$A/predsrc CRAWL_PROF_ROOT=$A/prof_neg node crawl.mjs --modes cdp --sites $A/sites_neg2000.jsonl --out $A/runs_v4_neg --workers 4 --settle 4000 >> $A/neg.log 2>&1; echo NEG_DONE >> $A/neg.log
