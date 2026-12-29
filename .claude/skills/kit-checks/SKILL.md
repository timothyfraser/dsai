---
name: kit-checks
description: How to run and read the check scripts that some chapter folders, NN_name/, have (check.sh, check*.py). Each prints one PASS or FAIL line per check and exits 1 on any FAIL. Covers the stub modes (AGENT_STUB=1, DECISION_STUB=1, VV_STUB=1 and the others), the =bad runs that are broken on purpose, and what to do with a FAIL. Use when someone asks to run a module check, reads a PASS/FAIL line, or wants to see a check fail on purpose.
---

# Running the kit's check scripts

The root `README.md` explains the folders. This skill is how to run a check script and read what it
says. Some chapter folders `NN_name/` have one: `check.sh`, or a `check*.py`. The course map
(`.claude/skills/superagent/reference/course-map.md`) lists them. Read the comment at the top of the
script first; it names the module and prints the exact usage.

## What a run looks like

One line per check, starting with `PASS` or `FAIL`, sometimes with a short reason in brackets, then a
summary line. Real output from `AGENT_STUB=1 bash 11_local_agents/check.sh`:

```
AGENT_STUB=1: checking a scratch copy, no model.
PASS  C1 the toy test passes
PASS  C2 only convert.py changed
PASS  C3 the four-line report exists and parses
PASS  C4 the report agrees with the result
4 of 4 checks pass.
```

The script exits 0 when nothing failed and 1 when any check failed, so you can chain it:
`bash check.sh && echo ready`. Some checks cannot be scripted (does the page look right, is the
reasoning good); a person reads those. A script saying "4 of 4 checks pass" does not mean the work is done.

## Stub modes: see it pass before you start

Most scripts read an environment variable that swaps your work for a small example built into the
folder, so no server, key or model is needed. Set it on the same line as the command:

| Variable | Used for | What `=1` does |
|---|---|---|
| `DECISION_STUB` | the `check_decision.py` scripts | checks the saved example decision |
| `VV_STUB` | module 11, V&V | checks the outputs already on disk |
| `UI_STUB` | module 12, interfaces | checks the example folder in `fixture/` |
| `AGENT_STUB` | module 16, local agents | applies a known-good fix on a scratch copy |
| `LINEAGE_STUB` | module 22, data architecture | replays the saved store, response and page |

Not every script has a stub mode: open the script and read its header.

## `=bad`: broken on purpose

Where a script accepts `bad` (for example `AGENT_STUB=bad`, `DECISION_STUB=bad`), it checks an example
that was broken on purpose so you can see what a FAIL looks like and which line names the problem.
Real output from `AGENT_STUB=bad bash 11_local_agents/check.sh`:

```
AGENT_STUB=bad: checking a scratch copy, no model.
PASS  C1 the toy test passes
FAIL  C2 only convert.py changed  (tests/test_convert.py changed)
PASS  C3 the four-line report exists and parses
PASS  C4 the report agrees with the result
3 of 4 checks pass.
```

Run the `=1` version first (all PASS), then the `=bad` version (at least one FAIL), then your own. Only a
script you have watched fail can be trusted when it says PASS.

## Running it on your own work

```bash
bash 11_local_agents/check.sh                          # your own job folder
python3 01_query_api/check_decision.py path/to/your/DECISION.md   # a file argument, where the header says so
```

Run from the repo root or from the module folder. Most use only the standard library; the header names
any package a script needs.

## When a line says FAIL

1. Read the bracket after the line: it says what the script saw.
2. Fix one thing, run again. Do not change the check script to make it pass.
3. If a check seems wrong, show the FAIL line to the instructor; do not edit the script.
4. Never put a key in a file to get past a check. The key check exists to catch exactly that.
5. Quote the final PASS/FAIL output when you tell anyone the task is done.

An agent must paste the real output of the check, not a summary, before it says a check passes.
