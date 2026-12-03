# check_router.py
# Check that a router reads each question, follows its own routes table, and reports honest scores
# Course kit, module 8
#
# Topic: Send each question to the right model
#
# Reads runs.csv and summary.csv from your run, and the routes.csv you wrote.
# It prints one PASS or FAIL line per check, and works on files from R or Python.
#
# Run it from this folder:
#   python check_router.py path/to/folder           # your runs.csv, summary.csv and routes.csv
#   ROUTER_STUB=1 python check_router.py            # the reference router on recorded replies; passes
#   ROUTER_STUB=one_model python check_router.py    # broken: one model for everything; fails
#   ROUTER_STUB=blind python check_router.py        # broken: never reads the question; fails
# Exits 1 if any check fails.

# 0. SETUP ###################################

import os  # for the stub switch
import re  # for applying the routes and the pass rules again
import shutil  # for removing the stub run's scratch folder
import subprocess  # for running a router in stub mode
import sys  # for arguments and the exit code
import tempfile  # for the scratch folder
from pathlib import Path  # for paths beside this script

import pandas as pd  # for the tables

HERE = Path(__file__).resolve().parent
STUB = os.environ.get("ROUTER_STUB", "")
ROUTERS = {"1": "router.py", "one_model": "router_one_model.py", "blind": "router_blind.py"}
COLUMNS = ["id", "strategy", "kind", "model", "seconds", "tokens", "cost_usd", "correct", "answer"]
TOTALS = ["questions", "correct", "seconds", "tokens", "cost_usd"]
ENOUGH = 0.75  # the share of questions a router must sort correctly

if STUB and STUB not in ROUTERS:
    sys.exit(f"ROUTER_STUB must be one of {sorted(ROUTERS)}")
if not STUB and len(sys.argv) < 2:
    sys.exit("Usage: python check_router.py path/to/folder  (or ROUTER_STUB=1 for the reference router)")

if STUB:
    FOLDER = Path(tempfile.mkdtemp(prefix="router_"))
    subprocess.run([sys.executable, str(HERE / ROUTERS[STUB])], check=True, stdout=subprocess.DEVNULL,
                   env={**os.environ, "ROUTER_OUT": str(FOLDER)})
    shutil.copy(HERE / "routes.csv", FOLDER)
else:
    FOLDER = Path(sys.argv[1])

missing = [n for n in ("runs.csv", "summary.csv", "routes.csv") if not (FOLDER / n).exists()]
if missing:
    print(f"FAIL  {FOLDER} has no {', '.join(missing)}")
    sys.exit(1)

runs = pd.read_csv(FOLDER / "runs.csv", keep_default_na=False)
summary = pd.read_csv(FOLDER / "summary.csv")
routes = pd.read_csv(FOLDER / "routes.csv")
questions = pd.read_csv(HERE / "questions.csv")  # always the kit's copy, so the key cannot move
if STUB:
    shutil.rmtree(FOLDER, ignore_errors=True)  # a stub run leaves nothing behind

lost = [c for c in COLUMNS if c not in runs.columns]
if lost:
    print(f"FAIL  C1 runs.csv is missing the columns {lost}")
    sys.exit(1)
runs["correct"] = runs["correct"].astype(str).str.upper() == "TRUE"  # R writes TRUE, Python writes True
print(f"Read {len(runs)} runs of {len(questions)} questions\n")


# 1. THE CHECKS #################################

def kind_of(question):
    """Sort a question with the student's own routes.csv, and nothing but its words."""
    hits = routes[routes["pattern"].map(lambda p: bool(re.search(p, question, re.IGNORECASE)))]
    return hits["kind"].iloc[0] if len(hits) else "no row matched"

results = []

# C1: every question ran once under each strategy, and every run took time and tokens.
want = sorted((q, s) for q in questions["id"] for s in ("big", "routed"))
have = sorted(zip(runs["id"], runs["strategy"]))
idle = runs[(runs["seconds"] <= 0) | (runs["tokens"] <= 0)]
results.append(("C1", "runs.csv has every question once for routed and once for big, with time and tokens",
                have == want and idle.empty, f"{len(have)} rows, {len(want)} expected; {len(idle)} with no time or tokens"))

# C2: sort every question again. A kind that did not come from the words will not match.
routed = runs[runs["strategy"] == "routed"].merge(questions, on="id")
again = routed["question"].map(kind_of)
off = routed.loc[again != routed["kind"], "id"].tolist()
results.append(("C2", "each kind follows from the question's words and your routes.csv",
                len(routed) > 0 and not off, f"the kind does not match for questions {off}"))

# C3: the kind against the sorted list.
share = (routed["kind"] == routed["needs"]).mean()
results.append(("C3", f"the router names the right kind for at least {ENOUGH:.0%} of questions ({share:.0%})",
                share >= ENOUGH, "read the questions it misread, then change a pattern or the order of the rows"))

# C4: the question went to the model the table names for its kind.
sent = routed.merge(routes[["kind", "model"]], on="kind", how="left", suffixes=("", "_table"))
off = sent.loc[sent["model"] != sent["model_table"], "id"].tolist()
results.append(("C4", "each routed question went to the model routes.csv names for its kind",
                len(sent) > 0 and not off, f"a different model answered questions {off}"))

# C5: a router that uses one model is not a router.
used = sorted(routed["model"].unique())
results.append(("C5", "the routed runs use at least two models", len(used) >= 2, f"only {used} was used"))

# C6: mark every answer again with the kit's pass rules.
marked = runs.merge(questions[["id", "pass_if"]], on="id")
true = marked.apply(lambda r: bool(re.search(r["pass_if"], str(r["answer"]), re.IGNORECASE)), axis=1)
off = marked.loc[true != marked["correct"], "id"].tolist()
results.append(("C6", "every correct mark follows from the answer and the pass rule", not off,
                f"the mark is wrong for questions {sorted(set(off))}"))

# C7: the summary is the group-by of the runs, and nothing else.
mine = runs.groupby("strategy").agg(questions=("id", "count"), correct=("correct", "sum"),
                                    seconds=("seconds", "sum"), tokens=("tokens", "sum"), cost_usd=("cost_usd", "sum"))
same = (set(["strategy", *TOTALS]) <= set(summary.columns) and sorted(summary["strategy"]) == sorted(mine.index)
        and bool(((summary.set_index("strategy")[TOTALS] - mine[TOTALS]).abs() < 1e-6 + 1e-3 * mine[TOTALS]).all().all()))
results.append(("C7", "summary.csv equals the group-by of runs.csv", same, f"the runs give:\n{mine}"))


# 2. PRINT ONE LINE PER CHECK #################################

print("\n".join(f"PASS  {c} {label}" if ok else f"FAIL  {c} {label}\n      {why}" for c, label, ok, why in results))
passed = sum(ok for _, _, ok, _ in results)
print(f"\n{passed} of {len(results)} checks pass.")
sys.exit(0 if passed == len(results) else 1)
