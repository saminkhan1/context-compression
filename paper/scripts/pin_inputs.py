"""Verify and pin every model input.
1. Regenerated TOON sets (scripts/export_sets.sh) match the ids and gold answers in bench/results2.
2. Local DataBench parquet files match the LFS sha256 of the pinned HF revision (needs network once).
3. Writes inputs.lock (sha256 of every exported set file and DataBench file, plus pins).
Usage: .venv/bin/python scripts/pin_inputs.py [--offline]
"""
import hashlib, json, sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
R2 = P.parent / "bench" / "results2"
HF_REPO, HF_REV = "cardiffnlp/databench", "e75d53add267d2f9cfa32efd65ad77f0807adfad"
sha = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
bad = 0

print("== TOON sets vs bench/results2")
for setdir in sorted((P / "data" / "sets").iterdir()):
    qs = {q["id"]: q["groundTruth"] for q in json.loads((setdir / "questions.json").read_text())}
    used = {}
    for f in (R2 / setdir.name).glob("*.graded.jsonl") if (R2 / setdir.name).exists() else []:
        for l in open(f):
            r = json.loads(l); used[str(r["id"])] = r["expected"]
    if not used:
        print(f"  --  {setdir.name}: {len(qs)} questions (no results2 counterpart; dev/new set)"); continue
    miss = [i for i in used if i not in qs and str(i) not in map(str, qs)]
    qs_s = {str(k): v for k, v in qs.items()}
    diff = [i for i in used if i in qs_s and json.dumps(qs_s[i], sort_keys=True) != json.dumps(used[i], sort_keys=True)]
    ok = not miss and not diff
    bad += not ok
    print(f"  {'OK ' if ok else 'BAD'} {setdir.name}: {len(used)} used ids, missing {len(miss)}, gold mismatches {len(diff)}")

print("== DataBench vs HF", HF_REPO, HF_REV[:10])
db = P / "data" / "databench" / "data"
local = {str(f.relative_to(db.parent)): sha(f) for f in sorted(db.rglob("*.parquet"))}
if "--offline" not in sys.argv:
    from huggingface_hub import HfApi
    remote = {}
    for e in HfApi().list_repo_tree(HF_REPO, repo_type="dataset", revision=HF_REV, path_in_repo="data", recursive=True, expand=True):
        if getattr(e, "lfs", None) is not None:
            remote[e.path] = e.lfs.sha256
    mism = [k for k in local if remote.get(k) != local[k]]
    ok = not mism and len(local) == len([k for k in remote if k.endswith(".parquet")])
    bad += not ok
    print(f"  {'OK ' if ok else 'BAD'} {len(local)} local parquet files, {len(remote)} remote LFS files, mismatches {len(mism)} {mism[:3]}")

lock = {"toon": {"repo": "https://github.com/toon-format/toon", "commit": "22caca3", "patch_sha256": sha(P / "inputs" / "toon-seed.patch")},
        "databench": {"repo": HF_REPO, "revision": HF_REV, "files": local},
        "sets": {str(f.relative_to(P / "data")): sha(f) for f in sorted((P / "data" / "sets").rglob("*.json"))}}
old = json.loads((P / "inputs.lock").read_text()) if (P / "inputs.lock").exists() else {}
lock.update({k: v for k, v in old.items() if k not in lock})  # keep external-benchmark pins (e.g. oolong-synth)
(P / "inputs.lock").write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n")
print(f"wrote inputs.lock ({len(lock['sets'])} set files, {len(local)} DataBench files)")
print("ALL CHECKS PASS" if not bad else f"{bad} CHECK(S) FAILED"); sys.exit(1 if bad else 0)
