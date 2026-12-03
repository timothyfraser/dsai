# router.py
# Read a question, decide what it needs, and send it to the model you picked for that need
# Pairs with router.R
# Course kit, module 8
#
# Topic: Send each question to the right model
#
# Your decisions are in routes.csv, not in this code. Each row of routes.csv is
# one kind of question: the words that give it away, the model it goes to, and why.
#
# Run it from this folder:
#   ROUTER_STUB=1 python router.py   # no model: reads stub_replies.csv
#   python router.py                 # live: Ollama with granite4:3b, and GEMINI_API_KEY set
# Writes runs.csv and summary.csv. Then run check_router.py.

# 0. SETUP ###################################

import os  # for the output folder
import re  # for looking for words in a question
from pathlib import Path  # for paths

import pandas as pd  # for the tables

from ask import BIG, HERE, ask, is_correct  # the kit's model calls and marking

OUT = Path(os.environ.get("ROUTER_OUT", "."))  # where runs.csv and summary.csv go
questions = pd.read_csv(HERE / "questions.csv")
routes = pd.read_csv(HERE / "routes.csv")


# 1. THE ROUTER #################################

def route(question):
    """Return the kind of a question, from its words alone."""
    # Keep the rows whose pattern appears in the question, then take the first one.
    # So the order of routes.csv matters: the top row wins a tie.
    hits = routes[routes["pattern"].map(lambda p: bool(re.search(p, question, re.IGNORECASE)))]
    return hits["kind"].iloc[0]


# 2. TWO STRATEGIES #################################

# The router never sees the needs column. That is the answer key, and it is for scoring only.
picked = questions.assign(kind=questions["question"].map(route))
# The join turns a kind into a model.
routed = picked.merge(routes[["kind", "model"]], on="kind").assign(strategy="routed")
# The plan to beat: one big model for everything.
big = picked.assign(model=BIG, strategy="big")

todo = pd.concat([routed, big]).sort_values(["strategy", "id"]).reset_index(drop=True)
replies = todo.apply(lambda r: pd.Series(ask(r["model"], r["id"], r["question"])), axis=1)
runs = pd.concat([todo, replies], axis=1)
runs["correct"] = runs.apply(lambda r: is_correct(r["answer"], r["pass_if"]), axis=1)


# 3. SCORE #################################

runs[["id", "strategy", "kind", "model", "seconds", "tokens", "cost_usd", "correct", "answer"]].to_csv(
    OUT / "runs.csv", index=False)

summary = runs.groupby("strategy", as_index=False).agg(
    questions=("id", "count"), correct=("correct", "sum"), seconds=("seconds", "sum"),
    tokens=("tokens", "sum"), cost_usd=("cost_usd", "sum"))
summary.to_csv(OUT / "summary.csv", index=False)
print(summary.to_string(index=False))

# Where did each kind win or lose? This table is the one to argue from.
by_need = runs.groupby(["needs", "strategy"], as_index=False).agg(
    correct=("correct", "sum"), seconds=("seconds", "sum"), cost_usd=("cost_usd", "sum"))
print("\n" + by_need.to_string(index=False))

# The questions the router misread. Read each one and say what fooled it.
wrong = picked[picked["kind"] != picked["needs"]]
print(f"\nRight kind for {len(picked) - len(wrong)} of {len(picked)} questions. Misread:")
print(wrong[["id", "needs", "kind"]].to_string(index=False))
