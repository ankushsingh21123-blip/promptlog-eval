"""promptlog-eval: guard checks, latency/failure stats and a prompt change log for LLM calls.

The model is injected. Tests and the public demo use FakeModel, a scripted stand-in, so the
repo runs with no API key and no cost. Nothing here claims results from a real model.
"""
import re, time, json, statistics

BAD_PATTERNS = [r"(?i)ignore (all|previous) instructions", r"\b\d{12}\b", r"(?i)api[_-]?key\s*[:=]\s*\S+"]


class ModelError(Exception):
    pass


class FakeModel:
    """Scripted model. Each reply is (text, delay_seconds) or an Exception instance."""
    def __init__(self, script):
        self.script, self.i = list(script), 0

    def __call__(self, prompt, timeout):
        item = self.script[self.i % len(self.script)]
        self.i += 1
        if isinstance(item, Exception):
            raise item
        text, delay = item
        if delay > timeout:
            raise ModelError("timeout")
        return text, delay


def check_answer(text, must_include=(), max_chars=400):
    """Return list of problems. Empty list means the answer passes."""
    problems = []
    if not text or not text.strip():
        problems.append("empty")
    if len(text) > max_chars:
        problems.append("too_long")
    for w in must_include:
        if w.lower() not in text.lower():
            problems.append("missing:" + w)
    for p in BAD_PATTERNS:
        if re.search(p, text):
            problems.append("unsafe_pattern")
            break
    return problems


def call_with_budget(model, prompt, timeout=2.0, retries=1, max_prompt_chars=2000):
    """Call a model with a time limit and capped retries. Returns a result dict."""
    if len(prompt) > max_prompt_chars:
        return {"ok": False, "error": "prompt_too_long", "attempts": 0, "latency": 0.0}
    last = "unknown"
    for attempt in range(1, retries + 2):
        try:
            text, latency = model(prompt, timeout)
            return {"ok": True, "text": text, "attempts": attempt, "latency": latency}
        except ModelError as e:
            last = str(e)
    return {"ok": False, "error": last, "attempts": retries + 1, "latency": 0.0}


def run_suite(model, cases, **kw):
    rows = []
    for c in cases:
        r = call_with_budget(model, c["prompt"], **kw)
        problems = check_answer(r["text"], c.get("must_include", ())) if r["ok"] else ["call_failed:" + r["error"]]
        rows.append({"id": c["id"], "ok": r["ok"], "problems": problems, "latency": r["latency"], "attempts": r["attempts"]})
    return rows


def summarize(rows):
    lat = sorted(r["latency"] for r in rows if r["ok"])
    p95 = lat[min(len(lat) - 1, int(0.95 * len(lat)))] if lat else None
    return {
        "cases": len(rows),
        "passed": sum(1 for r in rows if not r["problems"]),
        "call_failures": sum(1 for r in rows if not r["ok"]),
        "failure_rate": round(sum(1 for r in rows if not r["ok"]) / len(rows), 3) if rows else 0.0,
        "median_latency": round(statistics.median(lat), 3) if lat else None,
        "p95_latency": p95,
    }


class PromptLog:
    """Short written record of every prompt change and what it did."""
    def __init__(self):
        self.entries = []

    def record(self, version, prompt, rows):
        s = summarize(rows)
        prev = self.entries[-1]["summary"] if self.entries else None
        delta = None if prev is None else s["passed"] - prev["passed"]
        self.entries.append({"version": version, "prompt": prompt, "summary": s, "passed_delta": delta})
        return self.entries[-1]

    def to_json(self):
        return json.dumps(self.entries, indent=2)
