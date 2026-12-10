# check.py
# Graded lab 6: a spoken note becomes a work order, offline, with a page
# Course kit, lab 6 (Module 12 with Module 18's audio pipeline)
#
# Topic: Checking a voice-to-page system with one script
#
# This script wraps two kits. Module 18's checks test the audio pipeline.
# Module 12's check tests the page's evidence. The lab's own checks read
# what your team filed: three drafts, one confirmation, and DECISION.md.
# It prints one PASS / FAIL / SKIP line per check, C1 to C10.
# It does not judge whether your page is good. A person does that.
#
# Run it from the top of the course repo, on your team's lab folder:
#   python3 kit/lab-06/check.py my-lab-06
# Try it first in stub mode. No model, no microphone and no browser are needed:
#   LAB_STUB=1 python3 kit/lab-06/check.py      (the finished example: passes)
#   LAB_STUB=bad python3 kit/lab-06/check.py    (the flawed example: fails named checks)
#
# Your lab folder holds:
#   work_orders.csv     the three drafts your pipeline filed, with the network off
#   confirmations.csv   what the Confirm button stored: audio_file, confirmed_by, confirmed_at, status
#   DECISION.md         Module 18's decision file, with your word error rate
#   page/               the page; it reads work_orders.csv and has one Confirm button
#   ui-lab/             Module 12's evidence: brief, tokens, audit, shots, critique, rationale
#   pipeline/           your copy of 03_voice_note_to_work_order.py (optional: without it,
#                       the kit's own pipeline is checked)
# Exit code 0 means no check failed.

# 0. SETUP ###################################

import csv  # for the drafts and the confirmations
import os  # for paths + environment
import re  # for URLs and times
import subprocess  # for running the two kits' checks
import sys  # for this Python + the exit code
from datetime import datetime  # for reading confirmed_at
from pathlib import Path  # for paths

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
REPO = KIT.parent
M18 = KIT / "module-18"
M12 = KIT / "module-12"
STUB = os.getenv("LAB_STUB", "")
if STUB == "1":
    LAB = HERE / "example"
elif STUB == "bad":
    LAB = HERE / "example_bad"
else:
    LAB = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

# The pipeline under test: LAB_PIPELINE, else the team's pipeline/ folder, else the kit's own.
PIPELINE = Path(os.getenv("LAB_PIPELINE", "")) if os.getenv("LAB_PIPELINE") else (
    LAB / "pipeline" if (LAB / "pipeline").is_dir() else M18)
AUDIO = os.getenv("AUDIO_PATH", str(REPO / "06_agents" / "06_jfk_short.wav"))

# The work order from Module 18. Change FORM_FIELDS in DECISION.md's check if your form differs.
REQUIRED = ["asset", "location", "problem", "priority", "safety_hazard", "action_requested"]
COLUMNS = ["recorded_at", "audio_file", "transcript"] + REQUIRED + ["status"]
PRIORITIES = ["low", "medium", "high"]
UNKNOWN = ("not stated", "unknown", "not given")  # the legal ways to say "the note did not say"
NOTES = int(os.getenv("LAB_NOTES", "3"))  # clear, noisy, and one missing a fact
CONFIRM_COLUMNS = ["audio_file", "confirmed_by", "confirmed_at", "status"]
LOCAL = re.compile(r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])([:/]|$)")

results = []

def report(status, name, detail=""):
    results.append(status)
    print(f"{status:4}  {name}" + (f"  ({detail})" if detail else ""))

def read_csv(path):
    if not path.exists():
        return None, []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def run(script, extra_env=None, args=()):
    env = dict(os.environ, KIT_DIR=str(PIPELINE), AUDIO_PATH=AUDIO)
    env.update(extra_env or {})
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True,
                          env=env, encoding="utf-8")

def line_for(output, tag):
    """The PASS / FAIL line a kit check printed for one of its checks, e.g. 'C5'."""
    for line in output.splitlines():
        if re.match(rf"^(PASS|FAIL|SKIP)\s+{tag}\b", line):
            return line
    return ""

header, drafts = read_csv(LAB / "work_orders.csv")
print(f"mode: {'stub (' + STUB + ')' if STUB else 'real'}; folder {LAB}; pipeline {PIPELINE}")


# 1. C1: OFFLINE ###################################

# Module 18's C1 runs the pipeline in stub mode. A stub cannot reach the network, so the
# script also reads the pipeline's code: any address that is not this machine is a cloud call.
m18 = run(M18 / "04_check.py")
c1 = line_for(m18.stdout, "C1")
cloud = []
for code in sorted(PIPELINE.glob("*.py")) + sorted(PIPELINE.glob("*.R")):
    for n, text in enumerate(code.read_text(encoding="utf-8").splitlines(), 1):
        if text.strip().startswith("#"):
            continue
        for url in re.findall(r"https?://[^\s'\"()]+", text):
            if not LOCAL.match(url):
                cloud.append(f"{code.name}:{n} {url}")
ok = c1.startswith("PASS") and not cloud
report("PASS" if ok else "FAIL", "C1 the pipeline runs and calls nothing off this machine",
       "" if ok else ("a cloud call: " + "; ".join(cloud[:3]) if cloud else c1 or m18.stdout.strip()[-200:]))


# 2. C2 TO C4: THE THREE DRAFTS YOUR TEAM FILED ###################################

ok = header == COLUMNS and len(drafts) == NOTES
report("PASS" if ok else "FAIL", f"C2 work_orders.csv has the agreed columns and {NOTES} rows, one per note",
       "" if ok else ("work_orders.csv is missing" if header is None else f"rows={len(drafts)} columns={header}"))

bad = []
for i, row in enumerate(drafts, 1):
    blank = [f for f in REQUIRED if (row.get(f) or "").strip() == ""]
    if blank:
        bad.append(f"row {i} blank: {', '.join(blank)}")
    if row.get("priority") not in PRIORITIES + list(UNKNOWN):
        bad.append(f"row {i} priority={row.get('priority')!r}")
    if row.get("safety_hazard") not in ("True", "False") + UNKNOWN:
        bad.append(f"row {i} safety_hazard={row.get('safety_hazard')!r}")
ok = bool(drafts) and not bad
report("PASS" if ok else "FAIL", "C3 every required field is filled and fits the schema",
       "" if ok else ("; ".join(bad[:3]) or "no drafts"))

files = [(row.get("audio_file") or "").strip() for row in drafts]
not_draft = [f"row {i} status={row.get('status')!r}" for i, row in enumerate(drafts, 1) if row.get("status") != "draft"]
ok = bool(drafts) and not not_draft and all(files) and len(set(files)) == len(files)
report("PASS" if ok else "FAIL", "C4 every record is a draft and names its own recording",
       "" if ok else "; ".join(not_draft[:3]) or "a blank or repeated audio_file")


# 3. C5 AND C6: THE VALIDATOR AND THE OMITTED FACT ###################################

c5 = line_for(m18.stdout, "C5")
report("PASS" if c5.startswith("PASS") else "FAIL", "C5 a reply that breaks the schema files nothing",
       "" if c5.startswith("PASS") else c5 or "Module 18's check printed no C5")

refusal = run(M18 / "05_check_refusal.py")
marked = [f"row {i} {f}" for i, row in enumerate(drafts, 1) for f in REQUIRED
          if (row.get(f) or "").strip().lower() in UNKNOWN]
ok = refusal.returncode == 0 and bool(marked)
report("PASS" if ok else "FAIL", "C6 the omitted fact is refused or marked 'not stated', never guessed",
       f"marked: {', '.join(marked)}" if ok else ("the pipeline fills a blank: " + refusal.stdout.strip().splitlines()[0]
       if refusal.returncode else "no draft marks a fact as not stated; did a model fill the gap?"))


# 4. C7: DECISION.md ###################################

decision = run(M18 / "check_decision.py", {"DECISION_STUB": ""}, [str(LAB / "DECISION.md")])
last = (decision.stdout.strip().splitlines() or ["no output"])[-1]
report("PASS" if decision.returncode == 0 else "FAIL", "C7 DECISION.md is complete and cites your word error rate",
       last if decision.returncode else "")


# 5. C8 AND C9: THE PAGE AND THE CONFIRMATION ###################################

# A page that lists the drafts must read them from the CSV. A page that spells out an
# asset name in its own source has hard-coded its rows.
page = "\n".join(p.read_text(encoding="utf-8") for p in sorted((LAB / "page").rglob("*"))
                 if p.is_file() and p.suffix in (".html", ".js", ".jsx", ".ts", ".tsx", ".py", ".R", ".vue", ".svelte"))
hard = sorted({row["asset"] for row in drafts if row.get("asset") and row["asset"].lower() not in UNKNOWN
               and row["asset"] in page})
ok = bool(page) and "work_orders.csv" in page and not hard
report("PASS" if ok else "FAIL", "C8 the page lists the drafts from work_orders.csv",
       "" if ok else ("no page/ folder" if not page else f"hard-coded rows: {', '.join(hard)}" if hard
                      else "the page never reads work_orders.csv"))

cheader, confirms = read_csv(LAB / "confirmations.csv")
bad = []
for i, row in enumerate(confirms, 1):
    if not (row.get("confirmed_by") or "").strip():
        bad.append(f"row {i} has no confirmed_by")
    try:
        datetime.fromisoformat((row.get("confirmed_at") or "").replace("Z", "+00:00"))
    except ValueError:
        bad.append(f"row {i} confirmed_at={row.get('confirmed_at')!r} is not a time")
    if row.get("status") != "confirmed":
        bad.append(f"row {i} status={row.get('status')!r}")
    if row.get("audio_file") not in files:
        bad.append(f"row {i} names no draft")
ok = cheader is not None and all(c in cheader for c in CONFIRM_COLUMNS) and bool(confirms) and not bad
report("PASS" if ok else "FAIL", "C9 Confirm records who and when, and the draft becomes confirmed",
       "" if ok else ("confirmations.csv is missing" if cheader is None else "; ".join(bad[:3]) or "no confirmation stored"))


# 6. C10: MODULE 12'S PAGE CHECKS ###################################

# In stub mode Module 12 checks its own fixture; for a team, your ui-lab/ folder.
# Its phone-width check (check 6) needs Playwright, UI_URL and UI_API_GLOB; without them it says SKIP.
ui_env = {"UI_STUB": STUB} if STUB else {"UI_STUB": ""}
ui = run(M12 / "check.py", ui_env, [] if STUB else [str(LAB / "ui-lab")])
fails = [l.split(":", 1)[0].replace("FAIL ", "").strip() for l in ui.stdout.splitlines() if l.startswith("FAIL")]
summary = next((l for l in ui.stdout.splitlines() if l.startswith("RESULT")), "no RESULT line")
report("PASS" if ui.returncode == 0 else "FAIL", "C10 the page passes Module 12's checks",
       summary if ui.returncode == 0 else "Module 12 failed " + ", ".join(fails))


# 7. SUMMARY ###################################

print(f"\nRESULT: {results.count('PASS')} passed, {results.count('FAIL')} failed, {results.count('SKIP')} skipped"
      + ("  (stub: proves the checks, not your models)" if STUB else ""))
sys.exit(1 if "FAIL" in results else 0)
