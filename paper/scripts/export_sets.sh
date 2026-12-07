#!/bin/bash
# Regenerate the TOON-benchmark question sets used by the study, pinned to toon-format/toon@22caca3.
# Replaces the ad hoc `sed` edit: applies inputs/toon-seed.patch (BENCH_SEED env var) to a clean checkout.
# Usage: bash scripts/export_sets.sh [seed ...]     (default: 777 9001 9002 9003)
# Output: data/sets/{small,large}-<seed>/{accuracy-datasets,questions,formats}.json
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)"; REPO="$(cd "$P/.." && pwd)"
TOON="${TOON_REPO:-$P/data/toon-repo}"; PIN=22caca3
if [ ! -d "$TOON/.git" ]; then git clone -q https://github.com/toon-format/toon "$TOON"; fi
[ "$(git -C "$TOON" rev-parse --short=7 HEAD)" = "$PIN" ] || git -C "$TOON" checkout -q "$PIN"
if ! git -C "$TOON" diff --quiet -- benchmarks/src/datasets.ts; then
  git -C "$TOON" diff -- benchmarks/src/datasets.ts | cmp -s - "$P/inputs/toon-seed.patch" || { echo "toon-repo datasets.ts has foreign edits" >&2; exit 1; }
else
  git -C "$TOON" apply "$P/inputs/toon-seed.patch"
fi
[ -d "$TOON/node_modules" ] || (cd "$TOON" && pnpm install --frozen-lockfile=false >/dev/null)
export TOON_REPO="$TOON"
for s in "${@:-777 9001 9002 9003}"; do
  for s1 in $s; do
    BENCH_SEED=$s1 node "$REPO/bench/export.ts" "$P/data/sets/small-$s1" >/dev/null
    BENCH_SEED=$s1 node "$REPO/bench/export_large.ts" "$P/data/sets/large-$s1" >/dev/null
    echo "exported seed $s1"
  done
done
