# ask.py
# ask(): send one prompt to one model, time it, and log the reply
# Course kit, module 16
#
# Topic: Route to a bigger model only when the small one fails
#
# router.py imports this file. ask() sends a prompt to the small local model
# (granite4:3b, through Ollama) or the larger cloud model (Gemini Flash-Lite),
# and returns the reply with three measurements: seconds, tokens per second,
# and the memory the model holds on your laptop (0 for the cloud model).
# Every reply is also written to replies.csv, so check_router.py can recompute
# the routing rule from what the models actually said.
#
# No model handy? Set ROUTER_STUB=1 and ask() reads stub_replies.csv instead.
# Those replies are FAKE DATA, written by hand to give the check both easy and
# hard requests. The requests in requests.csv are FAKE DATA too.
#
# Uses only the Python standard library.

# 0. SETUP ###################################

import csv  # for the reply log
import json  # for reading replies and building requests
import os  # for the stub switch and the API key
import time  # for the stopwatch
import urllib.request  # for calling Ollama and Gemini
from pathlib import Path  # for paths beside this script

HERE = Path(__file__).resolve().parent
STUB = os.environ.get("ROUTER_STUB", "") != ""
OUT = Path(os.environ.get("ROUTER_OUT", "."))  # where runs.csv and replies.csv go
SMALL, LARGE = "granite4:3b", "gemini-flash-lite-latest"
TOLERANCE = 0.01  # two replies more than 1 percent apart count as a disagreement

with open(HERE / "stub_replies.csv", encoding="utf-8") as f:
    STUB_REPLIES = {(int(r["id"]), r["model"], int(r["attempt"])): r["reply"] for r in csv.DictReader(f)}


# 1. THE RUN-TIME CHECK #################################

def parse(reply):
    """The reply's JSON value as a number, or None if it is not the JSON asked for."""
    try:
        value = json.loads(reply.strip().strip("`").removeprefix("json"))["value"]
        return float(value)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


def fails_check(reply_1, reply_2):
    """True when a request is hard: a reply is not JSON, or the two disagree by more than 1 percent."""
    a, b = parse(reply_1), parse(reply_2)
    if a is None or b is None:
        return True
    return abs(a - b) > TOLERANCE * max(abs(a), abs(b), 1e-9)


# 2. CALL A MODEL #################################

def post(url, body, headers=None):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def call_ollama(prompt):
    out = post("http://localhost:11434/api/generate", {"model": SMALL, "prompt": prompt, "stream": False})
    # Ollama counts the tokens it wrote and the nanoseconds it spent writing them.
    speed = out.get("eval_count", 0) / max(out.get("eval_duration", 1) / 1e9, 1e-9)
    with urllib.request.urlopen("http://localhost:11434/api/ps", timeout=30) as r:
        loaded = json.loads(r.read()).get("models", [])
    memory = sum(m.get("size", 0) for m in loaded if m.get("name", "").startswith(SMALL)) / 1e9
    return out.get("response", ""), speed, memory


def call_gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{LARGE}:generateContent"
    start = time.time()
    out = post(url, {"contents": [{"parts": [{"text": prompt}]}]}, {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    text = out["candidates"][0]["content"]["parts"][0]["text"]
    tokens = out.get("usageMetadata", {}).get("candidatesTokenCount", 0)
    return text, tokens / max(time.time() - start, 1e-9), 0.0  # a cloud model holds no memory on your laptop


def ask(model, prompt, request_id, attempt=1):
    """Send one prompt to one model. Returns the reply, seconds, tokens per second and memory in GB."""
    start = time.time()
    if STUB:
        text = STUB_REPLIES[(int(request_id), model, attempt)]
        speed, memory = (18.0, 2.1) if model == SMALL else (150.0, 0.0)  # stub figures, not measurements
        seconds = 1.5 if model == SMALL else 0.8
    else:
        text, speed, memory = call_ollama(prompt) if model == SMALL else call_gemini(prompt)
        seconds = time.time() - start
    log = OUT / "replies.csv"
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["id", "model", "attempt", "reply"])
        w.writerow([request_id, model, attempt, text])
    return {"model": model, "text": text, "seconds": seconds, "tokens_per_s": speed, "memory_gb": memory}
