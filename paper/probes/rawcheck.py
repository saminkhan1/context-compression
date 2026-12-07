"""Find the raw /v1/completions prompt that reproduces the chat template (needed for truncation and surgery probes).
Compares prompt_tokens and greedy outputs between chat and raw candidates on a short prompt."""
import json, sys, urllib.request
sys.path.insert(0, '.')
import harness2 as h
BASE = "http://127.0.0.1:8020/v1"
def post(path, body):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=600).read())
SYS = h.H.SYSTEM
USER = "How many letters 'a' are in the word 'banana'? Answer with a number."
chat = post("/chat/completions", {"model": h.MODEL, "max_tokens": 300, "reasoning_effort": "minimal", "temperature": 0,
            "messages": [{"role": "system", "content": SYS}, {"role": "user", "content": USER}]})
m = chat["choices"][0]["message"]; cpt = chat["usage"]["prompt_tokens"]
print("chat prompt_tokens", cpt, "| reasoning:", repr((m.get("reasoning_content") or m.get("reasoning") or "")[:150]), "| content:", repr(m.get("content")))
E = "Thinking effort level: 0.1"
def msg(role, txt): return f"<|message_{role}|><|content_text|>{txt}<|end_message|>"
cands = {
  "effort,sys": msg("system", E) + msg("system", SYS),
  "sys,effort": msg("system", SYS) + msg("system", E),
  "effort+sys": msg("system", E + "\n\n" + SYS),
  "sys+effort": msg("system", SYS + "\n\n" + E),
  "effort+sys1": msg("system", E + "\n" + SYS),
}
for name, pre in cands.items():
    raw = pre + msg("user", USER) + "<|message_model|><|content_thinking|>"
    r = post("/completions", {"model": h.MODEL, "prompt": raw, "max_tokens": 300, "temperature": 0})
    print(f"{name:12s} prompt_tokens {r['usage']['prompt_tokens']} {'MATCH' if r['usage']['prompt_tokens']==cpt else ''} | {repr(r['choices'][0]['text'][:150])}")
