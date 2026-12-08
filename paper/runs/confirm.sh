#!/bin/bash
# Confirmatory pipeline for PREREGISTRATION_v3 (frozen with it; hashed by scripts/freeze.sh). Resumable: the harness
# resumes by (id, arm, repeat), and a build is skipped when its directory exists.
#
#   DRY=1 bash runs/confirm.sh          every stage on the DEV split at tiny scale -> data/dry-v3, runs/dry-v3
#   bash runs/confirm.sh                confirmatory (TEST split) -> data/test-v3, runs/v3
#   STAGES="smoke A" bash runs/confirm.sh   run a subset of stages (default: all, in the order below)
#
# Stage order follows the hard-stop priority (§7): E runs last, and its agent-llm-final arm runs first on the
# first 4 windows per cell, so a cut removes the later windows.
# The positive-control smoke always uses DEV items (no test item is spent on it). A failing smoke blocks every stage.
set -u
cd "$(dirname "$0")/.."
PYB=.venv/bin/python; H="$PYB harness2.py"; W=2; MT=32000
DRY=${DRY:-0}
if [ "$DRY" = 1 ]; then
  SPLIT=dev; D=data/dry-v3; R=runs/dry-v3; LIM="--limit 2"
  A_SIZES="50 200"; A_T=1; A_R=1; C_SIZES="50 200"; C_T=1; C_R=1; TRUNC_ROWS=200; ZERO_ROWS="50 200"; ZERO_S=1
  D_T=1; D_R=1; F_SIZES="200"; F_R=1; E_PERCELL=1; E_SUB=1; LLM_FIRST=1
else
  SPLIT=test; D=data/test-v3; R=runs/v3; LIM=""
  A_SIZES="50 200 800 1600"; A_T=8; A_R=2; C_SIZES="50 200 400 800 1600"; C_T=6; C_R=2; TRUNC_ROWS=400; ZERO_ROWS="50 400"; ZERO_S=5
  D_T=12; D_R=3; F_SIZES="200 800 1600"; F_R=2; E_PERCELL=8; E_SUB=2; LLM_FIRST=4
fi
STAGES=${STAGES:-"build smoke A C B D F E"}
mkdir -p "$R"; LOG="$R/confirm.log"
say() { echo "== $* $(date '+%F %T')" | tee -a "$LOG"; }
ids() { $PYB scripts/ids.py "$@" $LIM >> "$LOG"; }
grade() { $PYB grade2.py "$@" >> "$LOG" 2>&1; }
want() { case " $STAGES " in *" $1 "*) return 0;; *) return 1;; esac; }
E_WIN="spam:8192 spam:16384 spam:32768 trec_coarse:8192 trec_coarse:16384 trec_coarse:32768"

if want build; then
  say BUILD start
  for k in 0 1 5; do
    [ -d $D/A-k$k ] && continue
    $PYB gen.py needle $D/A-pop-k$k --split $SPLIT --sizes $A_SIZES --tables $A_T --k $k --base-k 5 >> "$LOG"
    $PYB gen.py needle $D/A-iv-k$k --split $SPLIT --sizes $A_SIZES --tables $A_T --k $k --base-k 5 --invocab >> "$LOG"
    $PYB scripts/merge_sets.py $D/A-k$k $D/A-pop-k$k $D/A-iv-k$k >> "$LOG"
  done
  [ -d $D/C ] || $PYB gen.py build $D/C --split $SPLIT --sizes $C_SIZES --widths narrow wide --tables $C_T >> "$LOG"
  [ -d $D/D-tiny ] || $PYB gen.py needle $D/D-tiny --split $SPLIT --sizes 16 24 --tables $D_T --k 3 >> "$LOG"
  [ -d $D/F ] || $PYB realgen.py build $D/F --split $SPLIT --sizes $F_SIZES >> "$LOG"
  if [ ! -d $D/E ]; then
    if [ "$DRY" = 1 ]; then
      $PYB -I extgen.py oolong data/external/oolong-synth@81d2f8d $D/E --windows $E_WIN --per-cell $E_PERCELL --structured 0 --pattern 'validation-*.parquet' >> "$LOG"
    else
      OT=data/external/oolong-synth-test@81d2f8d
      [ -f $OT/fetch_log.json ] || $PYB -I scripts/fetch_oolong_test.py $OT >> "$LOG" || { say BUILD fetch FAILED; exit 1; }
      $PYB -I extgen.py oolong $OT $D/E --windows $E_WIN --per-cell $E_PERCELL --structured 0 --pattern 'test-*.parquet' >> "$LOG"
    fi
  fi
  say BUILD done
fi

if want smoke; then
  say SMOKE start; S=$R/smoke
  $PYB scripts/ids.py data/ext/oolong-dev $S-ids-sem.json --regimes semantic --limit 2 >> "$LOG"
  $PYB scripts/ids.py data/ext/oolong-dev $S-ids-hyb.json --regimes hybrid --limit 2 >> "$LOG"
  $PYB scripts/ids.py data/gen/dev-tiny $S-ids-tiny.json --limit 2 >> "$LOG"
  $PYB scripts/ids.py data/gen/dev-p3 $S-ids-p3.json --ops count lookup --widths narrow --rows 50 --limit 2 >> "$LOG"
  $H gen:data/ext/oolong-dev $S-ids-sem.json $S/oolong agent agent-final --workers $W --max-tokens $MT >> "$LOG"
  $H gen:data/ext/oolong-dev $S-ids-sem.json $S/oolong agent-llm-final --workers 1 --max-tokens $MT >> "$LOG"
  $H gen:data/ext/oolong-dev $S-ids-hyb.json $S/oolong slice-read read-csv --workers $W --max-tokens $MT >> "$LOG"
  $H gen:data/gen/dev-tiny $S-ids-tiny.json $S/tiny agent choice --workers $W --max-tokens $MT >> "$LOG"
  $H gen:data/gen/dev-p3 $S-ids-p3.json $S/p3 read-csv read-json-compact --workers $W --max-tokens $MT >> "$LOG"
  $PYB scripts/smoke_check.py $S/oolong $S/tiny $S/p3 | tee -a "$LOG" || { say SMOKE FAILED - nothing else runs; exit 1; }
  say SMOKE done
fi

if want A; then
  say A start
  for k in 0 1 5; do
    ids $D/A-k$k $R/ids-A-k$k.json
    $H gen:$D/A-k$k $R/ids-A-k$k.json $R/A/k$k read-csv --repeats $A_R --workers $W --max-tokens $MT >> "$LOG"; grade $R/A/k$k/*.jsonl
  done
  say A done
fi

if want C; then
  say C start
  for n in $C_SIZES; do   # per-N blocks: csv then json-compact back to back (§2 session rule)
    ids $D/C $R/ids-C-n$n.json --rows $n --not-width-rows wide:1600
    $H gen:$D/C $R/ids-C-n$n.json $R/C read-csv --repeats $C_R --workers $W --max-tokens $MT >> "$LOG"
    if [ "$n" -le 800 ]; then
      ids $D/C $R/ids-Cj-n$n.json --rows $n --widths narrow
      $H gen:$D/C $R/ids-Cj-n$n.json $R/C read-json-compact --repeats $C_R --workers $W --max-tokens $MT >> "$LOG"
    fi
  done
  grade $R/C/*.jsonl
  say C done
fi

if want B; then
  say B start; mkdir -p $R/probes
  $PYB probes/zerothink.py gen:$D/A-k5 $R/probes/zero-A.jsonl --rows 50 --samples $ZERO_S --workers $W >> "$LOG"
  $PYB probes/zerothink.py gen:$D/C $R/probes/zero-C.jsonl --rows $ZERO_ROWS --samples $ZERO_S --workers $W \
    $( [ "$DRY" = 1 ] && echo "--ops count lookup" ) >> "$LOG"
  $PYB probes/truncate.py $D/C $R/C $R/probes/truncate.jsonl --rows $TRUNC_ROWS --ops lookup count sum \
    --fracs 0 0.25 0.5 0.75 1 --workers $W >> "$LOG"
  say B done
fi

if want D; then
  say D start
  ids $D/D-tiny $R/ids-D-tiny.json
  $H gen:$D/D-tiny $R/ids-D-tiny.json $R/D/tiny read-csv agent choice --repeats $D_R --workers $W --max-tokens $MT >> "$LOG"
  ids $D/C $R/ids-D-p50.json --rows 50
  $H gen:$D/C $R/ids-D-p50.json $R/D/p50 read-csv agent choice --repeats $D_R --workers $W --max-tokens $MT >> "$LOG"
  grade $R/D/tiny/*.jsonl; grade $R/D/p50/*.jsonl
  say D done
fi

if want F; then
  say F start
  ids $D/F $R/ids-F.json
  $H gen:$D/F $R/ids-F.json $R/F read-csv --repeats $F_R --workers $W --max-tokens $MT >> "$LOG"; grade $R/F/*.jsonl
  say F done
fi

if want E; then
  say E start
  ids $D/E $R/ids-E-sem.json --regimes semantic
  ids $D/E $R/ids-E-hyb.json --regimes hybrid
  ids $D/E $R/ids-E-sh.json --regimes semantic hybrid
  ids $D/E $R/ids-E-sem-first.json --regimes semantic --first-windows $LLM_FIRST
  $H gen:$D/E $R/ids-E-sem-first.json $R/E agent-llm-final --workers 1 --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-sh.json $R/E read-csv --workers $W --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-hyb.json $R/E slice-read --workers $W --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-sem.json $R/E agent agent-final --workers $W --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-sem.json $R/E agent-llm-final --workers 1 --max-tokens $MT >> "$LOG"
  # noise subsample: the first E_SUB windows per cell get a second repeat (25% of windows)
  ids $D/E $R/ids-E-sem-sub.json --regimes semantic --first-windows $E_SUB
  ids $D/E $R/ids-E-hyb-sub.json --regimes hybrid --first-windows $E_SUB
  ids $D/E $R/ids-E-sh-sub.json --regimes semantic hybrid --first-windows $E_SUB
  $H gen:$D/E $R/ids-E-sh-sub.json $R/E read-csv --repeats 2 --workers $W --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-hyb-sub.json $R/E slice-read --repeats 2 --workers $W --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-sem-sub.json $R/E agent agent-final --repeats 2 --workers $W --max-tokens $MT >> "$LOG"
  $H gen:$D/E $R/ids-E-sem-sub.json $R/E agent-llm-final --repeats 2 --workers 1 --max-tokens $MT >> "$LOG"
  grade $R/E/*.jsonl
  say E done
fi
say CONFIRM-DONE stages: $STAGES
