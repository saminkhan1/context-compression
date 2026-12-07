"""Harness for the "Read, Reason, or Run" study on an OpenAI-compatible backend (local Splash, Inkling-2-Mini).

Prompts come from the frozen bench/harness.py and bench/harness_db.py (imported, never modified), so the
model sees byte-identical text to the Haiku study. The frozen agent loop is mirrored exactly (stateless
turns that resend the whole transcript, first ```python block executed, <= 6 executions, 3,000-char output
truncation, FINAL: parsing).

Differences from the frozen harness, all logged per record:
  - backend: OpenAI-compatible /v1/chat/completions; per-call usage records input, output (includes
    reasoning), reasoning, finish_reason and latency;
  - repeats: every record is keyed (id, arm, repeat); runners resume by that key;
  - truncation: a call that ends with finish_reason == "length" yields no answer (actual = None,
    truncated = True). It is never regex-graded;
  - extra arms: agent-forced (a FINAL before any execution is rejected once with a fixed note) and
    agent-tool (native function calling, one tool: run_python).

Sources: toon:<set_dir> (TOON benchmark export), databench (paper/data/databench), gen:<dir> (gen.py), sem:<dir> (semgen.py).
Usage:
  .venv/bin/python harness2.py SOURCE IDS.json OUT_DIR ARM [ARM ...] [--repeats 3] [--effort minimal]
                               [--max-tokens 24000] [--workers 2]
ARM: read-<fmt> | agent | agent-nopreview | agent-forced | agent-final | agent-llm-final | agent-tool | agent-llm | slice-read | choice | choice-price   (fmt: toon, json-compact, json-pretty, csv)
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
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

P = Path(__file__).resolve().parent
REPO = P.parent
sys.path.insert(0, str(REPO / "bench"))
sys.path.insert(0, str(REPO))
import harness as H  # noqa: E402  frozen prompt builders (no CLI calls are made)
import harness_db as HD  # noqa: E402

URL = "http://127.0.0.1:8020/v1/chat/completions"
MODEL = "inkling-2-mini"
PY = str(P / ".venv" / "bin" / "python")
FORCE_NOTE = "\n\n[harness]\nYou must run Python on ./{file} at least once before giving FINAL."
# agent-final: once the execution budget is spent, a further code block is rejected once with this fixed note, so a
# budget-exhausted run yields an answer (or an explicit non-answer) instead of code being taken as FINAL text.
BUDGET_NOTE = "\n\n[harness]\nThe Python execution budget is used up; no more code will run. Give your best final answer now as FINAL: <answer>."
# Hybrid arm (C3): code may call the model on text. New text, appended to the frozen agent prompt.
HYBRID_NOTE = """

Inside your Python code you may also call a language model on text:
    from llm import ask, ask_many
    ask(instruction, text) -> short answer string
    ask_many(instruction, texts) -> list of answers (runs several requests at once)
Use it for judgments that need reading comprehension, such as what a free-text field means."""
SLICE_PROMPT = """A dataset is stored in ./data.json (in the directory where your code runs).

Summary of the file:
{summary}

Question: {question}

Do not answer the question. Write one Python 3 script that loads ./data.json and prints, as CSV with a header row,
only the rows and columns needed to answer the question. Filter only on structured columns (ids, categories, numbers,
dates). Never filter on free-text content: keep every row whose free text might matter, with its free-text column, and
leave reading the text to a later step. Reply with only a ```python code block."""
SLICE_MAX_CHARS = 200_000
LLM_PY = '''import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
URL, MODEL, EFFORT = {url!r}, {model!r}, {effort!r}
def ask(instruction, text):
    body = {{"model": MODEL, "max_tokens": 4000, "reasoning_effort": EFFORT,
            "messages": [{{"role": "user", "content": f"{{instruction}}\\n\\nText:\\n{{text}}\\n\\nAnswer briefly."}}]}}
    t = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {{"Content-Type": "application/json"}}), timeout=900).read())
    u = r.get("usage", {{}})
    with open("llm_usage.jsonl", "a") as fh:
        fh.write(json.dumps({{"input": u.get("prompt_tokens", 0), "output": u.get("completion_tokens", 0),
                             "reasoning": (u.get("completion_tokens_details") or {{}}).get("reasoning_tokens", 0),
                             "finish": r["choices"][0].get("finish_reason"), "latency": round(time.time() - t, 2), "sub": True}}) + "\\n")
    return (r["choices"][0]["message"].get("content") or "").strip()
def ask_many(instruction, texts):
    with ThreadPoolExecutor(4) as ex:
        return list(ex.map(lambda t: ask(instruction, t), texts))
'''
TOOL = {"type": "function", "function": {
    "name": "run_python", "description": "Run a Python 3 script in the directory that holds the data file and return its printed output.",
    "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}}}


def fingerprint() -> str:
    h = hashlib.sha256(Path(__file__).read_bytes())
    h.update(H.prompt_fingerprint().encode())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- backend
def chat(messages: list, effort: str, max_tokens: int, tools: list | None = None) -> dict:
    body = {"model": MODEL, "max_tokens": max_tokens, "reasoning_effort": effort, "messages": messages}
    if tools:
        body["tools"] = tools
    err = None
    for attempt in range(4):
        try:
            t = time.time()
            req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=3600).read())
            ch = r["choices"][0]
            u = r.get("usage", {})
            return {"message": ch["message"], "content": ch["message"].get("content") or "",
                    "reasoning_text": ch["message"].get("reasoning_content") or ch["message"].get("reasoning") or "",
                    "usage": {"input": u.get("prompt_tokens", 0), "output": u.get("completion_tokens", 0),
                              "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                              "cached": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
                              "finish": ch.get("finish_reason"), "latency": round(time.time() - t, 2)}}
        except Exception as e:  # infrastructure error: back off and retry
            err = f"{type(e).__name__}: {e}"
            time.sleep(10 * (attempt + 1))
    return {"error": err}


def call(prompt: str, effort: str, max_tokens: int, system: str = H.SYSTEM) -> dict:
    return chat([{"role": "system", "content": system}, {"role": "user", "content": prompt}], effort, max_tokens)


def run_python(code: str, cwd: str, timeout: int = 60) -> str:
    # -I keeps the staged data dir off sys.path; the agent-llm helper (llm.py, written by the harness) is the one
    # module that must be importable, so its directory is added explicitly (bug fix 2026-12-07: before this, every
    # `from llm import ...` failed with ModuleNotFoundError and no sub-call ever ran).
    pre = "import sys as _sys; _sys.path.insert(0, '.')\n" if Path(cwd, "llm.py").exists() else ""
    Path(cwd, "step.py").write_text(pre + code)
    try:
        ex = subprocess.run([PY, "-I", "step.py"], capture_output=True, text=True, cwd=cwd, timeout=timeout)
        out = ex.stdout if ex.returncode == 0 else ex.stdout + "\nERROR:\n" + ex.stderr[-1500:]
    except subprocess.TimeoutExpired:
        out = "ERROR: timeout"
    return out.strip()


def tolerant_python_block(text: str):
    """Forced-final arms only: like the frozen first_python_block, but also accepts an info string after the fence
    (dev saw "```python code block"). The frozen arms keep the frozen parser."""
    m = re.search(r"```(?:python)?[^\n`]*\n(.*?)```", text, re.S)
    return m.group(1) if m else None


def shown(out: str) -> str:
    return out if len(out) <= H.OUT_TRUNC else out[: H.OUT_TRUNC] + "\n...[truncated]"


# ---------------------------------------------------------------- task sources
class Toon:
    """TOON-benchmark export (bench/export.ts layout). File: data.json (pretty JSON, as frozen)."""
    file = "data.json"

    def __init__(self, set_dir: str):
        sd = Path(set_dir)
        self.name = sd.name
        self.ds = {d["name"]: d for d in json.loads((sd / "accuracy-datasets.json").read_text()) if not d["corruption"]}
        self.formats = json.loads((sd / "formats.json").read_text())
        self.qs = {q["id"]: q for q in json.loads((sd / "questions.json").read_text()) if q["dataset"] in self.ds}

    def meta(self, q):
        return {"dataset": q["dataset"], "type": q["type"], "expected": q["groundTruth"],
                "answerType": q.get("answerType"), "normalizationOptions": q.get("normalizationOptions")}

    def read_prompt(self, q, fmt):
        d = self.ds[q["dataset"]]
        if fmt not in d["encodings"]:
            return None
        f = self.formats[fmt]
        return H.legacy.inline_prompt(f["primer"], fmt, f["fence"], d["encodings"][fmt], q["prompt"])

    def stage(self, q, tmp):
        Path(tmp, self.file).write_text(H.file_text(self.ds[q["dataset"]]["data"]))

    def agent_prompt(self, q, preview: bool):
        return H.agent_prompt(H.preview(self.ds[q["dataset"]]["data"]) if preview else None, q["prompt"])


class DataBench:
    """DataBench (HF revision pinned in inputs.lock). File: data.parquet, prompts from frozen harness_db."""
    file = "data.parquet"

    def __init__(self, qa_json: str = str(P / "pilots" / "db_test_qa.json")):
        self.name = "databench"
        self.root = P / "data" / "databench" / "data"
        self.qs = {q["id"]: q for q in json.loads(Path(qa_json).read_text())}
        self._df = {}

    def df(self, ds, which="all"):
        import pandas as pd
        k = (ds, which)
        if k not in self._df:
            self._df[k] = pd.read_parquet(self.root / ds / f"{which}.parquet")
        return self._df[k]

    def meta(self, q):
        return {"dataset": q["dataset"], "type": q["type"], "expected": q["answer"], "sample_expected": q.get("sample_answer")}

    def read_prompt(self, q, fmt):  # in-context reading of the 20-row sample table (DataBench Lite)
        return HD.table_prompt(self.df(q["dataset"], "sample").to_csv(index=False), q["question"], q["type"]) if fmt == "csv-lite" else None

    def stage(self, q, tmp):
        self.df(q["dataset"]).to_parquet(Path(tmp, self.file))

    def agent_prompt(self, q, preview: bool):
        return HD.agent_prompt(HD.table_preview(self.df(q["dataset"])) if preview else None, q["question"], q["type"])


def source(spec: str):
    kind, _, arg = spec.partition(":")
    if kind == "toon":
        return Toon(arg)
    if kind == "databench":
        return DataBench(arg) if arg else DataBench()
    if kind == "gen":
        import gen
        return gen.Source(arg)
    if kind == "sem":
        import semgen
        return semgen.Source(arg)
    raise SystemExit(f"unknown source {spec}")


# ---------------------------------------------------------------- arms
def run_arm(src, arm: str, q: dict, effort: str, max_tokens: int) -> dict:
    calls: list = []
    traces: list = []

    def log(d):
        calls.append(d["usage"])
        traces.append({"reasoning": d.get("reasoning_text", ""), "content": d.get("content", "")})

    def finish(actual, **kw):
        trunc = any(c["finish"] == "length" for c in calls if not c.get("sub"))
        return {"actual": None if trunc else actual, "truncated": trunc, "calls": calls, "turns": len(calls),
                "_traces": traces, **kw}

    if arm.startswith("read-"):
        prompt = src.read_prompt(q, arm.removeprefix("read-"))
        if prompt is None:
            return {"skip": True}
        d = call(prompt, effort, max_tokens)
        if "error" in d:
            return {"error": d["error"], "calls": calls}
        log(d)
        return finish(d["content"].strip(), prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16])

    with tempfile.TemporaryDirectory() as tmp:
        src.stage(q, tmp)
        if arm == "slice-read":
            return run_slice_read(src, q, tmp, effort, max_tokens, log, finish)
        if arm == "agent-tool":
            return run_tool_agent(src, q, tmp, effort, max_tokens, log, finish)
        if arm in ("choice", "choice-price"):
            return run_choice_agent(src, q, tmp, effort, max_tokens, log, finish, price=(arm == "choice-price"))
        task = src.agent_prompt(q, preview=(arm in ("agent", "agent-llm", "agent-final", "agent-llm-final")))
        uses_llm = arm in ("agent-llm", "agent-llm-final")
        forced_final = arm in ("agent-final", "agent-llm-final")
        timeout = 120
        if uses_llm:
            task += HYBRID_NOTE
            timeout = 1500
            Path(tmp, "llm.py").write_text(LLM_PY.format(url=URL, model=MODEL, effort=effort))
        convo, final, n_exec, forced, budget_noted = "", None, 0, False, False
        for _ in range(H.MAX_EXEC + 2):
            d = call(task + convo, effort, max_tokens)
            if "error" in d:
                return {"error": d["error"], "calls": calls}
            log(d)
            if d["usage"]["finish"] == "length":
                break
            reply = d["content"].strip()
            block = tolerant_python_block(reply) if forced_final else H.first_python_block(reply)
            if block is not None and n_exec < H.MAX_EXEC:
                n_exec += 1
                out = run_python(block, tmp, timeout)
                if uses_llm:  # account sub-calls made from inside the code
                    u = Path(tmp, "llm_usage.jsonl")
                    if u.exists():
                        calls.extend(json.loads(l) for l in u.read_text().splitlines() if l.strip())
                        u.unlink()
                convo += f"\n\n[your reply]\n{reply}\n\n[execution output]\n{shown(out)}"
                continue
            if forced_final and block is not None and not budget_noted:
                budget_noted = True
                convo += f"\n\n[your reply]\n{reply}" + BUDGET_NOTE
                continue
            if arm == "agent-forced" and n_exec == 0 and not forced:
                forced = True
                convo += f"\n\n[your reply]\n{reply}" + FORCE_NOTE.format(file=src.file)
                continue
            m = re.findall(r"^\s*FINAL:\s*(.*)$", reply, re.M)
            final = m[-1].strip() if m else reply
            break
        code_as_final = final is not None and tolerant_python_block(final) is not None
        return finish(final if final is not None else "", executions=n_exec, forced=forced, transcript=convo,
                      hit_limit=final is None, code_as_final=code_as_final, budget_noted=budget_noted, prompt_sha=hashlib.sha256(task.encode()).hexdigest()[:16])


def run_slice_read(src, q, tmp, effort, max_tokens, log, finish):
    """Hybrid (C3): code selects the slice (stage 1, up to 2 tries), the model reads only the slice (stage 2)."""
    data = json.loads(Path(tmp, src.file).read_text())
    task = SLICE_PROMPT.format(summary=H.preview(data), question=q["prompt"])
    convo, out = "", None
    for _ in range(3):
        d = call(task + convo, effort, max_tokens)
        if "error" in d:
            return {"error": d["error"]}
        log(d)
        if d["usage"]["finish"] == "length":
            return finish("", stage="select")
        block = H.first_python_block(d["content"]) or d["content"]
        out = run_python(block, tmp, 120)
        failed = out.startswith("ERROR") or "\nERROR:\n" in out
        if not failed and len(out.strip().splitlines()) >= 2:
            break
        note = "Fix the script." if failed else "The script printed no data rows. Filter only on structured columns and print the rows."
        convo += f"\n\n[your reply]\n{d['content'].strip()}\n\n[execution output]\n{shown(out)}\n\n{note}"
    clipped = len(out) > SLICE_MAX_CHARS
    sl = out[:SLICE_MAX_CHARS]
    f = json.loads((P / "data" / "sets" / "small-9001" / "formats.json").read_text())["csv"]
    prompt = H.legacy.inline_prompt(f["primer"], "csv", f["fence"], sl, q["prompt"])
    d = call(prompt, effort, max_tokens)
    if "error" in d:
        return {"error": d["error"]}
    log(d)
    return finish(d["content"].strip(), slice_rows=max(0, sl.count("\n")), slice_chars=len(out), slice_clipped=clipped,
                  transcript=convo + f"\n\n[slice]\n{sl[:20000]}")


READ_TOOL = {"type": "function", "function": {
    "name": "read_file", "description": "Return the full contents of the data file so you can read it directly.",
    "parameters": {"type": "object", "properties": {}, "required": []}}}
CHOICE_PROMPT = """A dataset is stored in ./{file}. Summary of the file:
{summary}

Question: {question}

You have two tools. read_file returns the whole file so you can read it yourself. run_python runs a Python 3 script
in the directory that holds the file and returns its printed output (truncated to {trunc} characters). Use whichever
you judge best, or both. When you are sure of the answer, reply with a single line:
FINAL: <answer>

{rules}"""
PRICE_NOTE = """

Facts about your own costs, measured on tasks like this one: reading a table and answering costs you about 7
reasoning tokens and 0.2 seconds per row the question has to examine, plus the file's tokens; a keyed lookup costs
about 50 reasoning tokens at any size; your counting errors become frequent beyond a few thousand rows. Running code
costs about 1,500 tokens in total regardless of table size, but code cannot understand free text."""


def run_choice_agent(src, q, tmp, effort, max_tokens, log, finish, price: bool):
    """C5 metacognition: the model chooses between reading the file into context and running code (native tools)."""
    data_text = Path(tmp, src.file).read_text()
    rows = json.loads(data_text)
    text = gen_csv(rows)
    prompt = CHOICE_PROMPT.format(file=src.file, summary=H.preview(rows), question=q["prompt"], trunc=H.OUT_TRUNC,
                                  rules=H.ANSWER_RULES) + (PRICE_NOTE if price else "")
    msgs = [{"role": "system", "content": H.SYSTEM}, {"role": "user", "content": prompt}]
    used, n_exec, final = [], 0, None
    for _ in range(H.MAX_EXEC + 3):
        d = chat(msgs, effort, max_tokens, tools=[READ_TOOL, TOOL])
        if "error" in d:
            return {"error": d["error"]}
        log(d)
        if d["usage"]["finish"] == "length":
            break
        m = d["message"]
        tcs = m.get("tool_calls") or []
        if tcs and n_exec < H.MAX_EXEC + 1:
            msgs.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": tcs})
            for tc in tcs:
                n_exec += 1
                name = (tc.get("function") or {}).get("name")
                used.append(name)
                if name == "read_file":
                    out = text
                else:
                    try:
                        code = json.loads(tc["function"]["arguments"]).get("code", "")
                    except (json.JSONDecodeError, KeyError, TypeError):
                        code = ""
                    out = shown(run_python(code, tmp, 120))
                msgs.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": out})
            continue
        t = (m.get("content") or "").strip()
        fm = re.findall(r"^\s*FINAL:\s*(.*)$", t, re.M)
        final = fm[-1].strip() if fm else t
        break
    choice = ("both" if {"read_file", "run_python"} <= set(used) else "read" if "read_file" in used
              else "code" if "run_python" in used else "none")
    return finish(final if final is not None else "", tools_used=used, choice=choice, price_note=price)


def gen_csv(rows):
    import gen
    return gen.to_csv(rows)


def run_tool_agent(src, q, tmp, effort, max_tokens, log, finish):
    """Native function calling. Same task text as `agent` (with preview); code arrives as tool calls."""
    msgs = [{"role": "system", "content": H.SYSTEM}, {"role": "user", "content": src.agent_prompt(q, preview=True)}]
    n_exec, final = 0, None
    for _ in range(H.MAX_EXEC + 2):
        d = chat(msgs, effort, max_tokens, tools=[TOOL] if n_exec < H.MAX_EXEC else None)
        if "error" in d:
            return {"error": d["error"]}
        log(d)
        if d["usage"]["finish"] == "length":
            break
        m = d["message"]
        tcs = m.get("tool_calls") or []
        if tcs and n_exec < H.MAX_EXEC:
            msgs.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": tcs})
            for tc in tcs:
                n_exec += 1
                try:
                    code = json.loads(tc["function"]["arguments"]).get("code", "")
                except (json.JSONDecodeError, KeyError, TypeError):
                    code = ""
                msgs.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": shown(run_python(code, tmp, 120))})
            continue
        text = (m.get("content") or "").strip()
        f = re.findall(r"^\s*FINAL:\s*(.*)$", text, re.M)
        final = f[-1].strip() if f else text
        break
    return finish(final if final is not None else "", executions=n_exec, hit_limit=final is None,
                  transcript=json.dumps(msgs[2:])[:200000])


# ---------------------------------------------------------------- runner
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source"); ap.add_argument("ids"); ap.add_argument("out_dir"); ap.add_argument("arms", nargs="+")
    ap.add_argument("--repeats", type=int, default=1); ap.add_argument("--effort", default="minimal")
    ap.add_argument("--max-tokens", type=int, default=24000); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--tag", default="", help="suffix for output file names, e.g. a budget cap label")
    a = ap.parse_args()
    src = source(a.source)
    ids = json.loads(Path(a.ids).read_text()) if a.ids != "all" else list(src.qs)
    qs = [src.qs[i] for i in ids if i in src.qs]
    out_dir = Path(a.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    fp, lock = fingerprint(), threading.Lock()
    for arm in a.arms:
        out = out_dir / f"{arm}{a.tag}.jsonl"
        done = set()
        if out.exists():
            for l in open(out):
                r = json.loads(l)
                if not r.get("error"):
                    done.add((r["id"], r["repeat"]))
        todo = [(q, k) for k in range(a.repeats) for q in qs if (q["id"], k) not in done]
        print(f"{src.name} {arm}{a.tag}: {len(todo)} runs (effort={a.effort}, max_tokens={a.max_tokens})", flush=True)

        def work(job, arm=arm, out=out):
            q, k = job
            t = time.time()
            r = run_arm(src, arm, q, a.effort, a.max_tokens)
            if r.get("skip"):
                return
            traces = r.pop("_traces", None)
            rec = {"id": q["id"], "arm": arm, "repeat": k, "source": src.name, **src.meta(q), "model": MODEL,
                   "effort": a.effort, "max_tokens": a.max_tokens, "harness": fp, "wall": round(time.time() - t, 1), **r}
            with lock:
                with open(out, "a") as fh:
                    fh.write(json.dumps(rec, default=str) + "\n")
                if traces is not None:  # full reasoning text, kept out of the main file
                    tdir = out_dir / "traces"; tdir.mkdir(exist_ok=True)
                    with gzip.open(tdir / f"{arm}{a.tag}.jsonl.gz", "at") as fh:
                        fh.write(json.dumps({"id": q["id"], "repeat": k, "calls": traces}) + "\n")

        with ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(work, todo))


if __name__ == "__main__":
    main()
