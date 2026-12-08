"""Download the OOLONG-synth TEST split at the pinned revision, keeping only shards with Study E rows.

Run only after PREREGISTRATION_v3 is timestamped (§3, Study E).
- For each of the 41 test shards, in order: stream it to disk, sha256 it, and read only the columns dataset,
  context_len and context_window_id (pyarrow; nothing in the file is executed).
- A shard is kept if it holds any row with dataset in {spam, trec_coarse} and context_len in {8192, 16384, 32768}.
  Otherwise it is deleted.
- The sha256 of every shard scanned, kept or not, goes to OUT_DIR/fetch_log.json, for appending to inputs.lock.
- Network: huggingface.co only, no authentication.
Usage: .venv/bin/python -I scripts/fetch_oolong_test.py data/external/oolong-synth-test@81d2f8d
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import pyarrow.parquet as pq

REV = "81d2f8d9349f6ff329d695f9be494051e9f05cb9"
URL = "https://huggingface.co/datasets/oolongbench/oolong-synth/resolve/{rev}/data/{name}"
DATASETS, LENGTHS, SHARDS = {"spam", "trec_coarse"}, {8192, 16384, 32768}, 41


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    log = {"revision": REV, "kept": {}, "scanned_not_kept": {}, "cells": {}}
    for i in range(SHARDS):
        name = f"test-{i:05d}-of-{SHARDS:05d}.parquet"
        dst = out / name
        if not dst.exists():
            tmp = dst.with_suffix(".part")
            with urllib.request.urlopen(URL.format(rev=REV, name=name), timeout=600) as r, open(tmp, "wb") as fh:
                while chunk := r.read(1 << 22):
                    fh.write(chunk)
            tmp.rename(dst)
        h = hashlib.sha256()
        with open(dst, "rb") as fh:
            while chunk := fh.read(1 << 22):
                h.update(chunk)
        t = pq.read_table(dst, columns=["dataset", "context_len", "context_window_id"]).to_pandas()
        hit = t[t.dataset.isin(DATASETS) & t.context_len.isin(LENGTHS)]
        if len(hit):
            log["kept"][name] = h.hexdigest()
            for (ds, ln), g in hit.groupby(["dataset", "context_len"]):
                log["cells"].setdefault(f"{ds}:{ln}", set()).update(int(x) for x in g.context_window_id.unique())
        else:
            log["scanned_not_kept"][name] = h.hexdigest()
            dst.unlink()
        print(f"{name}: {'KEEP' if len(hit) else 'drop'} ({len(hit)} rows)", flush=True)
    log["cells"] = {k: len(v) for k, v in sorted(log["cells"].items())}
    (out / "fetch_log.json").write_text(json.dumps(log, indent=1))
    print("windows per cell:", log["cells"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
