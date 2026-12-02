# check.py
# The lab's ten checks, C1 to C10, over one lab folder
# Course kit, lab 3
#
# Topic: Fit a model to the board and measure it
#
# Reads four files from a folder: bench.csv (one row per prompt per run per
# machine), summary.csv (your group-by), data-dictionary.md and DECISION.md.
# Prints one PASS or FAIL line per check. Each check names the flaw that fails it,
# so a FAIL tells you which line to look at. check.sh runs this for you.
#
# Run it from the top of the course repo:
#   python kit/lab-03/check.py path/to/your/lab/folder
#   BENCH_STUB=1 python kit/lab-03/check.py     # the worked example; must pass
#   BENCH_STUB=bad python kit/lab-03/check.py   # a folder broken on purpose; must fail
# Exits 1 if any check fails.
#
# Uses only the Python standard library.

# 0. SETUP ###################################

import csv  # for reading bench.csv and summary.csv
import os  # for paths and the stub switch
import re  # for reading the data dictionary
import statistics  # for the median, as your group-by takes it
import sys  # for arguments and the exit code
from collections import defaultdict  # for grouping rows by machine

from check_decision import check_decision, read_rows  # C7 to C10

HERE = os.path.dirname(os.path.abspath(__file__))
STUB = os.environ.get("BENCH_STUB", "")
COLUMNS = ["machine", "prompt_id", "run", "cold", "first_word_s", "words_per_s", "memory_gb"]
PROMPTS, RUNS = 10, 3
# The stated ceilings. A laptop or a Pi gives its first word in seconds, not minutes,
# and no small board writes 500 word-pieces a second. A number past these is a unit mix-up.
CEILING = {"first_word_s": 120, "words_per_s": 500, "memory_gb": 64}
TOL = 0.011  # summary values are rounded to two places

def num(x):
    """A number, or NaN when a cell is missing or not a number; NaN never matches."""
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")

if STUB:
    folder = os.path.join(HERE, "example_bad" if STUB == "bad" else "example")
else:
    folder = sys.argv[1] if len(sys.argv) > 1 else "."

def path(name):
    p = os.path.join(folder, name)
    if not os.path.exists(p):
        sys.exit(f"FAIL  {p} is not here. Every lab folder needs {name}.")
    return p

results = []

# 1. BENCH.CSV ###################################

with open(path("bench.csv"), newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    header = reader.fieldnames or []
    bench = list(reader)

# C1: exactly the seven columns, in order
results.append(("C1", header == COLUMNS,
                f"bench.csv columns are {header}; expected {COLUMNS}"))

by_machine = defaultdict(list)
_ = [by_machine[r.get("machine", "")].append(r) for r in bench]

# C2: each machine has ten prompts times three runs
counts = {m: len({(r.get("prompt_id"), r.get("run")) for r in rows}) for m, rows in by_machine.items()}
short = {m: n for m, n in counts.items() if n != PROMPTS * RUNS or len(by_machine[m]) != PROMPTS * RUNS}
results.append(("C2", bool(counts) and not short,
                f"rows per machine {short or counts}; each needs {PROMPTS} prompts x {RUNS} runs = {PROMPTS * RUNS}"))

# C3: exactly one cold row per machine, and it is the machine's first row
def cold_ok(rows):
    colds = [i for i, r in enumerate(rows) if r.get("cold", "").upper() == "TRUE"]
    return colds == [0] and rows[0].get("run") == "1"
bad_cold = [m for m, rows in by_machine.items() if not cold_ok(rows)]
results.append(("C3", bool(by_machine) and not bad_cold,
                f"machines whose cold rows are wrong: {bad_cold}; each needs one cold row, its first, run 1"))

# C4: every speed is positive and below the stated ceiling
def in_range(r, col):
    return 0 < num(r.get(col)) <= CEILING[col]
wild = [(r.get("machine"), r.get("prompt_id"), r.get("run"), c) for r in bench for c in CEILING if not in_range(r, c)]
results.append(("C4", bool(bench) and not wild,
                f"{len(wild)} value(s) out of range, first {wild[:1]}; ceilings {CEILING}"))

# 2. SUMMARY.CSV ###################################

# C5: the summary equals the group-by of bench.csv (machine, cold; the median of each measure)
groups = defaultdict(list)
_ = [groups[(r.get("machine"), r.get("cold", "").upper())].append(r) for r in bench]
expected = {k: {c: statistics.median(num(r.get(c)) for r in rows) for c in CEILING} for k, rows in groups.items()}
summary = read_rows(path("summary.csv"))
got = {(r.get("machine"), r.get("cold", "").upper()): r for r in summary}
def agrees(k):
    return k in got and all(abs(num(got[k].get(c)) - expected[k][c]) <= TOL for c in CEILING)
off = [k for k in expected if not agrees(k)] + [k for k in got if k not in expected]
results.append(("C5", bool(expected) and not off,
                f"summary rows that are not the group-by of bench.csv: {off}"))

# 3. DATA-DICTIONARY.MD ###################################

# C6: every column named, each with a unit ("none" is a unit for a label)
with open(path("data-dictionary.md"), encoding="utf-8") as f:
    rows = [[c.strip(" `") for c in l.strip().strip("|").split("|")] for l in f if l.strip().startswith("|")]
units = {r[0]: r[1] for r in rows if len(r) > 1}
no_unit = [c for c in COLUMNS if not units.get(c) or set(units[c]) <= set("-: ")]
results.append(("C6", not no_unit,
                f"columns with no row or no unit in data-dictionary.md: {no_unit}"))

# 4. DECISION.MD ###################################

with open(path("DECISION.md"), encoding="utf-8") as f:
    results += check_decision(f.read(), summary, bench)

# 5. REPORT ###################################

print(f"lab 3 checks over {folder}")
print("\n".join(f"{'PASS' if ok else 'FAIL'}  {c}  {msg}" for c, ok, msg in results))
failed = [c for c, ok, _ in results if not ok]
print(f"{len(results) - len(failed)} of {len(results)} pass" + (f"; failed {', '.join(failed)}" if failed else ""))
sys.exit(1 if failed else 0)
