# router_always.py
# BROKEN ON PURPOSE: always escalates, so check_router.py must FAIL it
# Course kit, module 16
#
# Run it from this folder:
#   ROUTER_STUB=1 python3 router.py   # no model: reads stub_replies.csv
#   python3 router.py                 # live: Ollama with granite4:3b, and GEMINI_API_KEY set
# Writes runs.csv (one row per request) and replies.csv (every reply), then prints a summary.

import pandas as pd  # for the data frame
from ask import ask, fails_check, SMALL, LARGE, HERE, OUT  # the kit's ask() and run-time check

requests = pd.read_csv(HERE / "requests.csv")

def route(row):
    # Ask the small model twice; the second answer is what lets us spot a guess
    a, b = ask(SMALL, row.prompt, row.id, 1), ask(SMALL, row.prompt, row.id, 2)
    # Hard: a reply is not the JSON asked for, or the two answers differ by more than 1 percent
    escalated = True  # the bug: every request goes to the larger model
    final = ask(LARGE, row.prompt, row.id, 1) if escalated else a
    return pd.Series({"id": row.id, "model": final["model"], "escalated": escalated,
                      "seconds": a["seconds"] + b["seconds"] + (final["seconds"] if escalated else 0),
                      "tokens_per_s": final["tokens_per_s"], "memory_gb": final["memory_gb"]})

runs = requests.apply(route, axis=1)
runs.to_csv(OUT / "runs.csv", index=False)
print(runs.groupby("model").agg(requests=("id", "count"), seconds=("seconds", "mean"),
                                tokens_per_s=("tokens_per_s", "mean"), memory_gb=("memory_gb", "max")))
print(f"escalation rate: {runs.escalated.mean():.2f}")
