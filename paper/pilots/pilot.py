"""Exploratory cross-model pilot (NOT part of the pre-registered study).

Re-uses the frozen prompt builders from bench/harness.py (imported, not modified) but sends the
prompts to a local OpenAI-compatible server (Splash, Inkling-2-Mini) instead of the claude CLI.
Writes only to the scratchpad. Agent loop mirrors harness.run_arm exactly (stateless turns,
first ```python block executed, <=6 executions, 3000-char truncation, FINAL: parsing).

Usage: venv/bin/python pilot.py <set_dir> <ids.json> <out_dir> ARM [ARM...] [--effort minimal] [--workers 2]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "bench"))
sys.path.insert(0, str(REPO))
import harness as H  # noqa: E402  (prompt builders only; no CLI calls)

URL = "http://127.0.0.1:8020/v1/chat/completions"
MODEL = "inkling-2-mini"
PY = str(Path(__file__).resolve().parents[1] / ".venv" / "bin" / "python")


def call(prompt: str, effort: str, max_tokens: int) -> dict:
    body = {"model": MODEL, "max_tokens": max_tokens, "reasoning_effort": effort,
            "messages": [{"role": "system", "content": H.SYSTEM}, {"role": "user", "content": prompt}]}
    for attempt in range(3):
        try:
            t = time.time()
            req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=1800).read())
            ch = r["choices"][0]
            u = r.get("usage", {})
            return {"content": ch["message"].get("content") or "", "finish": ch.get("finish_reason"),
                    "usage": {"input": u.get("prompt_tokens", 0), "output": u.get("completion_tokens", 0),
                              "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                              "cache_write": 0, "cache_read": 0},
                    "latency": time.time() - t}
        except Exception as e:  # infrastructure error: retry
            err = f"{type(e).__name__}: {e}"
            time.sleep(5 * (attempt + 1))
    return {"error": err}


def run_python(code: str, cwd: str, timeout: int = 60) -> str:
    Path(cwd, "step.py").write_text(code)
    try:
        ex = subprocess.run([PY, "-I", "step.py"], capture_output=True, text=True, cwd=cwd, timeout=timeout)
        out = ex.stdout if ex.returncode == 0 else ex.stdout + "\nERROR:\n" + ex.stderr[-1500:]
    except subprocess.TimeoutExpired:
        out = "ERROR: timeout"
    return out.strip()


def run_arm(arm: str, q: dict, ds: dict, formats: dict, effort: str, max_tokens: int) -> dict:
    data, question = ds["data"], q["prompt"]
    with tempfile.TemporaryDirectory() as tmp:
        if arm == "toon":
            f = formats["toon"]
            prompt = H.legacy.inline_prompt(f["primer"], "toon", f["fence"], ds["encodings"]["toon"], question)
            d = call(prompt, effort, max_tokens)
            if "error" in d:
                return {"error": d["error"]}
            return {"actual": d["content"].strip(), "calls": [d["usage"]], "turns": 1,
                    "latency": d["latency"], "finish": [d["finish"]]}
        Path(tmp, "data.json").write_text(H.file_text(data))
        summary = H.preview(data) if arm == "agent" else None
        task = H.agent_prompt(summary, question)
        convo, calls, final, n_exec, lat, fin = "", [], None, 0, 0.0, []
        for _ in range(H.MAX_EXEC + 1):
            d = call(task + convo, effort, max_tokens)
            if "error" in d:
                return {"error": d["error"], "calls": calls}
            calls.append(d["usage"]); lat += d["latency"]; fin.append(d["finish"])
            reply = d["content"].strip()
            block = H.first_python_block(reply)
            if block is not None and n_exec < H.MAX_EXEC:
                n_exec += 1
                out = run_python(block, tmp)
                shown = out if len(out) <= H.OUT_TRUNC else out[: H.OUT_TRUNC] + "\n...[truncated]"
                convo += f"\n\n[your reply]\n{reply}\n\n[execution output]\n{shown}"
                continue
            m = re.findall(r"^\s*FINAL:\s*(.*)$", reply, re.M)
            final = m[-1].strip() if m else reply
            break
        return {"actual": final or "", "calls": calls, "turns": len(calls), "executions": n_exec,
                "transcript": convo, "latency": lat, "finish": fin}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("set_dir"); ap.add_argument("ids"); ap.add_argument("out_dir"); ap.add_argument("arms", nargs="+")
    ap.add_argument("--effort", default="minimal"); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=24000)
    a = ap.parse_args()
    sd = Path(a.set_dir)
    datasets = {d["name"]: d for d in json.loads((sd / "accuracy-datasets.json").read_text()) if not d["corruption"]}
    want = set(json.loads(Path(a.ids).read_text()))
    questions = [q for q in json.loads((sd / "questions.json").read_text()) if q["id"] in want]
    formats = json.loads((sd / "formats.json").read_text())
    out_dir = Path(a.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    for arm in a.arms:
        out = out_dir / f"{arm}.jsonl"
        done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
        todo = [q for q in questions if q["id"] not in done]
        print(f"{arm}: {len(todo)} questions, effort={a.effort}", flush=True)

        def work(q, arm=arm, out=out):
            r = run_arm(arm, q, datasets[q["dataset"]], formats, a.effort, a.max_tokens)
            rec = {"id": q["id"], "arm": arm, "dataset": q["dataset"], "type": q["type"],
                   "expected": q["groundTruth"], "answerType": q.get("answerType"),
                   "normalizationOptions": q.get("normalizationOptions"), "model": MODEL,
                   "effort": a.effort, **r}
            with lock, open(out, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(f"  {arm} {q['id']} done", flush=True)

        with ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(work, todo))


if __name__ == "__main__":
    main()
