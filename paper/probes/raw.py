"""Raw /v1/completions access that reproduces the Inkling chat template exactly (verified by probes/rawcheck2.py).
Template (chat_template.jinja): system messages, then the effort message before the first non-system message, then the
user message; there is no generation prompt (the model emits <|message_model|> itself)."""
import json, urllib.request
BASE = "http://127.0.0.1:8020/v1"
EFF = {"none": "0", "minimal": "0.1", "low": "0.2", "medium": "0.7", "high": "0.9", "xhigh": "0.99"}

def msg(role, txt):
    return f"<|message_{role}|><|content_text|>{txt}<|end_message|>"

def prompt(system: str, user: str, effort: str = "minimal") -> str:
    return msg("system", system) + msg("system", f"Thinking effort level: {EFF[effort]}") + msg("user", user)

THINK = "<|message_model|><|content_thinking|>"          # start of the model's reasoning
ANSWER = "<|end_message|><|message_model|><|content_text|>"  # close reasoning, force the visible answer

def post(path, body, timeout=3600):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())

def complete(raw: str, max_tokens: int, temperature: float | None = None, stop=None) -> dict:
    body = {"model": "inkling-2-mini", "prompt": raw, "max_tokens": max_tokens}
    if temperature is not None: body["temperature"] = temperature
    if stop: body["stop"] = stop
    r = post("/completions", body)
    return {"text": r["choices"][0]["text"], "finish": r["choices"][0].get("finish_reason"), "usage": r.get("usage", {})}
