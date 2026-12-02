# bench.py
# Run the ten fixed prompts on this machine and write one row per prompt per run
# Pairs with bench.R
# Course kit, lab 3
#
# Topic: Fit a model to the board and measure it
#
# Measure the same way on every machine. This script empties the model from memory,
# then sends the ten prompts in prompts.csv three times each to a local Ollama model.
# The first row is the cold start: the model has to load before it can answer.
# Every later row is warm. It adds this machine's thirty rows to bench.csv,
# replacing any rows this machine wrote before.
#
# If you haven't already, install these packages...
# pip install pandas numpy requests
#
# Run it from your lab folder:
#   python bench.py laptop-a                 # live: needs `ollama pull granite4:3b`
#   BENCH_STUB=1 python bench.py laptop-a    # stub: made-up numbers, no model, any laptop

# 0. SETUP ###################################

import os  # for paths and settings
import sys  # for the machine name
import zlib  # for a stub seed that is the same on every computer

import numpy as np  # for the stub's made-up numbers
import pandas as pd  # for the table of prompts and results
import requests  # for talking to Ollama

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get("BENCH_MODEL", "granite4:3b")
HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
STUB = os.environ.get("BENCH_STUB", "") != ""
MACHINE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BENCH_MACHINE", "laptop")
OUT = sys.argv[2] if len(sys.argv) > 2 else "bench.csv"
RUNS = 3
COLUMNS = ["machine", "prompt_id", "run", "cold", "first_word_s", "words_per_s", "memory_gb"]

# 1. THE GRID: TEN PROMPTS TIMES THREE RUNS ###################################

prompts = pd.read_csv(os.path.join(HERE, "prompts.csv"))
grid = (
    pd.DataFrame({"run": range(1, RUNS + 1)})
    .merge(prompts, how="cross")  # every prompt in every run
    .sort_values(["run", "prompt_id"], ignore_index=True)
    .assign(machine=MACHINE)
)
grid["cold"] = grid.index == 0  # only the very first answer waits for the model to load

# 2. MEASURE ###################################

def ask(prompt):
    """Send one prompt; return the three measures Ollama reports for it."""
    body = {"model": MODEL, "prompt": prompt, "stream": False,
            "options": {"temperature": 0, "seed": 1, "num_predict": 64}}
    r = requests.post(f"{HOST}/api/generate", json=body, timeout=600).json()
    loaded = requests.get(f"{HOST}/api/ps", timeout=30).json().get("models", [])
    # Ollama reports durations in nanoseconds: divide by 1e9 for seconds.
    # It counts word-pieces (tokens), not words; we call them words, as the course does.
    return pd.Series({
        "first_word_s": (r.get("load_duration", 0) + r["prompt_eval_duration"]) / 1e9,
        "words_per_s": r["eval_count"] / (r["eval_duration"] / 1e9),
        "memory_gb": sum(m.get("size", 0) for m in loaded) / 1e9,
    })

if STUB:
    # Made-up numbers shaped like a laptop or a Pi 5, so the rest of the lab runs anywhere.
    rng = np.random.default_rng(zlib.crc32(MACHINE.encode()))
    slow = "pi" in MACHINE.lower()
    n = len(grid)
    measures = pd.DataFrame({
        "first_word_s": np.where(grid["cold"], 24.0 if slow else 6.0, 1.8 if slow else 0.25) * rng.normal(1, 0.05, n),
        "words_per_s": (4.6 if slow else 30.0) * rng.normal(1, 0.05, n),
        "memory_gb": 3.1 + rng.normal(0, 0.02, n),
    })
else:
    # Empty memory first, so run one is a true cold start (keep_alive 0 unloads the model).
    requests.post(f"{HOST}/api/generate", json={"model": MODEL, "keep_alive": 0}, timeout=60)
    measures = grid["prompt"].apply(ask)

# 3. WRITE ###################################

rows = (
    pd.concat([grid, measures], axis=1)
    .assign(cold=lambda d: d["cold"].map({True: "TRUE", False: "FALSE"}))
    .round({"first_word_s": 3, "words_per_s": 2, "memory_gb": 2})[COLUMNS]
)
old = pd.read_csv(OUT, dtype=str) if os.path.exists(OUT) else pd.DataFrame(columns=COLUMNS)
old = old[old["machine"] != MACHINE]  # a re-run replaces this machine's rows
pd.concat([old, rows.astype(str)], ignore_index=True).to_csv(OUT, index=False)
print(f"wrote {len(rows)} rows for {MACHINE} to {OUT}")
