#!/bin/bash
# Full v4 interim analysis chain (docs/realtime_pipeline.md §7). Usage: run_v4_pipeline.sh [out_dir]
set -e
cd "$(dirname "$0")/.."
R=/home/user/atr_data/runs_v4; S=/home/user/atr_data/shots_v4; A=${1:-/home/user/atr_data/an_v4}
mkdir -p $A
python3 extract_cases.py --runs $R --out $A/cases.jsonl --summary $A/cases.md
python3 extract_all.py --runs $R --shots $S --cases $A/cases.jsonl --out $A/all.jsonl --summary $A/all.md
python3 eval_shadow.py --runs $R --shots $S --labels $A/all.jsonl --cases $A/cases.jsonl --out $A/eval.jsonl --summary $A/eval.md
python3 analyze_restore_fail.py --eval $A/eval.jsonl --out $A/restore_fail.md > $A/restore_fail.out
python3 analyze_shadow_func_fp.py --runs $R --eval $A/eval.jsonl --cases $A/cases.jsonl --out $A/shadow_func_fp.jsonl > $A/func_fp.out
CAT="--runs $R --labels $A/all.jsonl --cases $A/cases.jsonl --eval $A/eval.jsonl --out $A/catalog.jsonl --summary $A/catalog.md --exemplars $A/exemplars.jsonl --prevalence $A/prevalence.jsonl --descendants $A/descendants.jsonl"
python3 catalog_ats.py $CAT > $A/cat.log
node classify_urls.mjs < $A/descendants.jsonl > $A/descendants_class.jsonl
python3 catalog_ats.py $CAT --desc-class $A/descendants_class.jsonl > $A/cat2.log
python3 llm_inputs.py --catalog $A/catalog.jsonl --eval $A/eval.jsonl --cases $A/cases.jsonl --runs $R \
  --cache /home/user/atr_data/code_cache --out $A/llm_inputs.jsonl --summary $A/llm_inputs.md --fetch
echo PIPE_DONE
