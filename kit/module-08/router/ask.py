# ask.py
# ask(): send one question to one model, and keep the time, the tokens and the cost
# Pairs with ask.R
# Course kit, module 8
#
# Topic: Send each question to the right model
#
# router.py imports this file. ask() sends a question to the small local model
# (granite4:3b, through Ollama) or the big cloud model (Gemini Flash-Lite), and
# returns the reply with what it cost you. is_correct() marks a reply against
# the pass rule in questions.csv, so no person and no model does the grading.
#
# No model handy? Set ROUTER_STUB=1 and ask() reads stub_replies.csv instead.
# The first line of that file says where its replies came from.

# If you haven't already, install these packages...
# pip install pandas requests python-dotenv

# 0. SETUP ###################################

import os  # for the stub switch and the API key
import re  # for finding the answer line and applying the pass rule
import time  # for the stopwatch
from pathlib import Path  # for paths beside this script

import pandas as pd  # for the recorded replies
import requests  # for calling Ollama and Gemini

HERE = Path(__file__).resolve().parent
STUB = os.environ.get("ROUTER_STUB", "") != ""
SMALL, BIG = "granite4:3b", "gemini-flash-lite-latest"

# Dollars per million tokens, going in and coming out. The local model has no bill.
# Google's free tier charges nothing. We use the PAID price, because that is
# what a system with real users would pay. These are Gemini 3.5 Flash-Lite's
# prices, read December 2026. Check them before you trust them:
# https://ai.google.dev/gemini-api/docs/pricing
PRICE = {SMALL: (0.0, 0.0), BIG: (0.30, 2.50)}

# The same last line is asked of every model, so one rule can mark them all.
LAST_LINE = "\n\nEnd your reply with one line that starts with ANSWER: and holds only the answer."


# 1. CALL A MODEL #################################

def call_small(prompt):
    out = requests.post("http://localhost:11434/api/generate", timeout=300, json={
        "model": SMALL, "prompt": prompt, "stream": False, "options": {"temperature": 0}}).json()
    return out["response"], out["prompt_eval_count"], out["eval_count"]


def call_big(prompt):
    out = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{BIG}:generateContent", timeout=300,
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0}})
    out.raise_for_status()  # a wrong key or a full quota stops here, loudly
    out = out.json()
    used = out["usageMetadata"]
    # Everything that is not the prompt is billed as output, including hidden thinking.
    return (out["candidates"][0]["content"]["parts"][0]["text"],
            used["promptTokenCount"], used["totalTokenCount"] - used["promptTokenCount"])


def ask(model, question_id, question):
    """Send one question to one model. Returns the reply, seconds, tokens and cost."""
    if STUB:
        said = STUB_REPLIES.loc[(model, question_id)]
        reply, seconds, t_in, t_out = said["reply"], said["seconds"], said["tokens_in"], said["tokens_out"]
    else:
        start = time.time()
        reply, t_in, t_out = (call_small if model == SMALL else call_big)(question + LAST_LINE)
        seconds = round(time.time() - start, 2)
    cost = (t_in * PRICE[model][0] + t_out * PRICE[model][1]) / 1e6
    return {"reply": reply, "answer": answer_line(reply), "seconds": seconds,
            "tokens": t_in + t_out, "cost_usd": round(cost, 8)}


# 2. MARK A REPLY #################################

def answer_line(reply):
    """What comes after the last ANSWER:, on one line. Empty if the model did not write one."""
    after = re.split(r"ANSWER:", reply)
    return " ".join(after[-1].split()) if len(after) > 1 else ""


def is_correct(answer, pass_if):
    """True when the answer line matches the question's pass rule."""
    return bool(re.search(pass_if, answer, re.IGNORECASE))


if STUB:  # line 1 of the file says where the replies came from, so skip it
    STUB_REPLIES = pd.read_csv(HERE / "stub_replies.csv", skiprows=1).set_index(["model", "id"])
else:
    try:
        from dotenv import load_dotenv  # only needed if your key lives in .env
        load_dotenv()
    except ImportError:
        pass
