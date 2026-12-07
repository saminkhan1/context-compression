"""Verify probes/raw.py reproduces chat: equal prompt_tokens and identical greedy reasoning on a real P3 prompt."""
import json, sys
sys.path.insert(0, '.'); sys.path.insert(0, 'probes')
import harness2 as h, raw
src = h.source("gen:data/gen/dev-p3")
q = next(x for x in json.load(open("data/gen/dev-p3/questions.json")) if x["id"] == "dev-n50-narrow-0:count")
qq = src.qs[q["id"]] if hasattr(src, "qs") else q
user = src.read_prompt(qq, "csv")
c = raw.post("/chat/completions", {"model": h.MODEL, "max_tokens": 1500, "reasoning_effort": "minimal", "temperature": 0,
             "messages": [{"role": "system", "content": h.H.SYSTEM}, {"role": "user", "content": user}]})
m = c["choices"][0]["message"]; cr = m.get("reasoning_content") or m.get("reasoning") or ""
r = raw.complete(raw.prompt(h.H.SYSTEM, user) + raw.THINK, 1500, temperature=0)
rr = r["text"].split("<|end_message|>")[0]
print("chat prompt_tokens", c["usage"]["prompt_tokens"], "raw prompt_tokens (minus 2 THINK tokens)", r["usage"]["prompt_tokens"] - 2)
n = next((i for i, (a, b) in enumerate(zip(cr, rr)) if a != b), min(len(cr), len(rr)))
print("chat reasoning chars", len(cr), "raw chars", len(rr), "identical prefix chars", n, "IDENTICAL" if cr.strip() == rr.strip() else "")
print("chat answer", repr(m.get("content")), "| raw tail", repr(r["text"][-80:]))
