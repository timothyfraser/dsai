# check_router.py
# Check that a router escalates exactly the requests its rule calls hard
# Course kit, module 16
#
# Topic: Route to a bigger model only when the small one fails
#
# Reads runs.csv and replies.csv from a router run and prints one PASS or FAIL
# line per check. R2 recomputes the routing rule from the small model's logged
# replies, so a router cannot pass by writing the right column by hand. Then it
# scores the routing against the answer key, which the router itself never sees.
#
# Run it:
#   python3 check_router.py path/to/folder      # a folder holding your runs.csv and replies.csv
#   ROUTER_STUB=1 python3 check_router.py       # runs router.py on the stub replies; passes
#   ROUTER_STUB=never python3 check_router.py   # router_never.py, broken on purpose; R2 and R3 fail
#   ROUTER_STUB=always python3 check_router.py  # router_always.py, broken on purpose; R2 and R3 fail
# Exits 1 if any check fails.
#
# Uses only the Python standard library to check; the stub runs need pandas for the router.

# 0. SETUP ###################################

import csv  # for reading the two CSVs
import os  # for the stub switch
import shutil  # for removing the stub run's scratch folder
import subprocess  # for running a router in stub mode
import sys  # for arguments and the exit code
import tempfile  # for a scratch folder for stub runs
from pathlib import Path  # for paths beside this script

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ask import fails_check, parse, SMALL, LARGE  # the same rule the router is asked to follow

STUB = os.environ.get("ROUTER_STUB", "")
COLUMNS = ["id", "model", "escalated", "seconds", "tokens_per_s", "memory_gb"]
ROUTERS = {"1": "router.py", "never": "router_never.py", "always": "router_always.py"}

if STUB:
    if STUB not in ROUTERS:
        print(f"ROUTER_STUB must be one of {sorted(ROUTERS)}")
        sys.exit(1)
    FOLDER = Path(tempfile.mkdtemp(prefix="router_"))
    env = {**os.environ, "ROUTER_OUT": str(FOLDER)}
    subprocess.run([sys.executable, str(HERE / ROUTERS[STUB])], env=env, check=True,
                   stdout=subprocess.DEVNULL)
elif len(sys.argv) > 1:
    FOLDER = Path(sys.argv[1])
else:
    print("Usage: python3 check_router.py path/to/folder  (or ROUTER_STUB=1 for the reference router)")
    sys.exit(1)


def read(name):
    path = FOLDER / name
    if not path.exists():
        print(f"FAIL  no {name} in {FOLDER}: run your router first")
        sys.exit(1)
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


runs, replies, requests = read("runs.csv"), read("replies.csv"), list(csv.DictReader(open(HERE / "requests.csv", encoding="utf-8")))
said = {(r["id"], r["model"], r["attempt"]): r["reply"] for r in replies}
print(f"Read {FOLDER}: {len(runs)} runs, {len(replies)} replies, {len(requests)} requests\n")


def truthy(x):
    return str(x).strip().lower() in ("true", "1", "yes")


def number(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


# 1. THE CHECKS #################################

results = []

# R1: one row per request, and the six columns.
have = list(runs[0].keys()) if runs else []
ids_ok = sorted(r["id"] for r in runs) == sorted(r["id"] for r in requests)
results.append(("R1", "runs.csv has one row per request and the six columns",
                ids_ok and all(c in have for c in COLUMNS),
                f"columns found {have}, needed {COLUMNS}; {len(runs)} rows for {len(requests)} requests"))

# R2: escalated is true exactly where the small model's two logged replies fail the run-time check.
should = {r["id"]: fails_check(said.get((r["id"], SMALL, "1"), ""), said.get((r["id"], SMALL, "2"), "")) for r in requests}
wrong = [r["id"] for r in runs if truthy(r.get("escalated")) != should.get(r["id"])]
results.append(("R2", "escalated is true exactly where the small replies fail the run-time check",
                bool(runs) and not wrong,
                f"rows where escalated disagrees with the rule: {wrong[:10]}{' ...' if len(wrong) > 10 else ''}"))

# R3: the escalation rate is above 0 and below 1.
rate = sum(truthy(r.get("escalated")) for r in runs) / max(len(runs), 1)
results.append(("R3", "the escalation rate is above 0 and below 1",
                0 < rate < 1,
                f"rate is {rate:.2f}: a router that never escalates, or always does, is not routing"))

# R4: positive seconds on every row, positive memory on every local row.
bad_s = [r["id"] for r in runs if not number(r.get("seconds")) > 0]
bad_m = [r["id"] for r in runs if r.get("model") == SMALL and not number(r.get("memory_gb")) > 0]
results.append(("R4", "every row has positive seconds, and every local row has positive memory",
                bool(runs) and not bad_s and not bad_m,
                f"rows without seconds: {bad_s[:10]}; local rows without memory: {bad_m[:10]}"))


# 2. PRINT ONE LINE PER CHECK #################################

failed = 0
for cid, label, ok, why in results:
    print(f"{'PASS' if ok else 'FAIL'}  {cid} {label}")
    if not ok:
        failed += 1
        print("      " + why)


# 3. SCORE THE ROUTING AGAINST THE KEY #################################
# The key is used only here, after routing, never to decide a route.

def correct(reply, req):
    value = parse(reply or "")
    return value is not None and abs(value - float(req["key"])) <= float(req["tolerance"]) * abs(float(req["key"]))

by_id = {r["id"]: r for r in runs}
routed = [correct(said.get((q["id"], by_id.get(q["id"], {}).get("model", SMALL), "1")), q) for q in requests]
small = [correct(said.get((q["id"], SMALL, "1")), q) for q in requests]
large = [correct(said.get((q["id"], LARGE, "1")), q) for q in requests if (q["id"], LARGE, "1") in said]
share = lambda xs: f"{sum(xs)}/{len(xs)}" if xs else "not run"
print(f"\nAccuracy: routed {share(routed)}, small only {share(small)}, "
      f"large only {share(large)} (large only covers the requests sent to it). Escalation rate {rate:.2f}.")

passed = len(results) - failed
print(f"{passed} of {len(results)} checks pass." + (" Now say in DECISION.md whether the router pays." if failed == 0 else ""))
if STUB:
    shutil.rmtree(FOLDER, ignore_errors=True)  # a stub run leaves nothing behind
sys.exit(1 if failed else 0)
