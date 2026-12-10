# check_decision.py
# Check that DECISION.md is complete, and that its numbers come from your bench
# Course kit, lab 3
#
# Topic: Fit a model to the board and measure it
#
# The lab asks you to say which machine does which job, with numbers. This script
# reads that decision, DECISION.md, and checks it is complete (C7), that it weighs
# at least two alternatives (C8), that its reason quotes a number from your summary
# table (C9), and that its cold start gives the seconds your bench measured (C10).
# It cannot tell you whether the choice is wise. A person reads the reason.
#
# Run it from your lab folder:
#   python check_decision.py DECISION.md summary.csv bench.csv
# check.py runs it for you. Exits 1 if any check fails.
#
# Uses only the Python standard library.

# 0. SETUP ###################################

import csv  # for reading the summary and the bench
import re  # for pulling numbers out of the text
import sys  # for arguments and the exit code

SECTIONS = ["The job", "Machines", "Alternatives", "Reason", "Cold start"]
NUMBER = re.compile(r"\d+(?:\.\d+)?")

# 1. HELPERS ###################################

def split_sections(text):
    """Return {heading: body} for every '## heading' in the text."""
    parts = re.split(r"^##\s+(.+?)\s*$", text, flags=re.M)
    # parts = [before, head1, body1, head2, body2, ...]
    return {head.strip(): body.strip() for head, body in zip(parts[1::2], parts[2::2])}

def numbers_in(text):
    return [float(n) for n in NUMBER.findall(text)]

def matches(value, targets, tol):
    # A number in prose is rounded; allow the rounding, nothing more.
    return any(abs(value - t) <= tol for t in targets)

def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

# 2. THE CHECKS ###################################

def check_decision(text, summary_rows, bench_rows):
    """Return a list of (check, ok, message)."""
    out = []
    sections = split_sections(text)

    # C7: all five sections present and filled
    missing = [s for s in SECTIONS if s not in sections]
    empty = [s for s in SECTIONS if s in sections and not sections[s]]
    out.append(("C7", not missing and not empty,
                f"sections missing {missing} or empty {empty}" if missing or empty
                else "all five sections present and filled"))

    # C8: at least two alternatives, each its own bullet
    bullets = [l for l in sections.get("Alternatives", "").splitlines() if re.match(r"\s*[-*]\s+\S", l)]
    out.append(("C8", len(bullets) >= 2,
                f"Alternatives has {len(bullets)} bullet(s); it needs at least two, one per line"))

    # C9: the reason quotes a number that is in the summary table
    measures = ["first_word_s", "words_per_s", "memory_gb"]
    summary_values = [float(r[m]) for r in summary_rows for m in measures if r.get(m)]
    quoted = numbers_in(sections.get("Reason", ""))
    hit = [q for q in quoted if matches(q, summary_values, 0.051)]
    out.append(("C9", bool(hit),
                f"Reason quotes {hit[0]}, which is in the summary" if hit
                else f"Reason quotes {quoted or 'no number'}; none is in summary.csv"))

    # C10: the cold-start line gives seconds that match the bench's cold rows
    cold_values = [float(r["first_word_s"]) for r in bench_rows if r.get("cold", "").upper() == "TRUE"]
    secs = [float(n) for n in re.findall(r"(\d+(?:\.\d+)?)\s*(?:s\b|sec|second)", sections.get("Cold start", ""))]
    hit = [s for s in secs if matches(s, cold_values, 0.051)]
    out.append(("C10", bool(hit),
                f"Cold start gives {hit[0]} s, a measured cold row" if hit
                else f"Cold start gives {secs or 'no seconds'}; the cold rows say {cold_values}"))
    return out

# 3. RUN ###################################

if __name__ == "__main__":
    path, summary_path, bench_path = (sys.argv[1:4] + ["DECISION.md", "summary.csv", "bench.csv"][len(sys.argv) - 1:])[:3]
    with open(path, encoding="utf-8") as f:
        results = check_decision(f.read(), read_rows(summary_path), read_rows(bench_path))
    print("\n".join(f"{'PASS' if ok else 'FAIL'}  {c}  {msg}" for c, ok, msg in results))
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)
