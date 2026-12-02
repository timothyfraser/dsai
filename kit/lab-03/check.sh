#!/usr/bin/env bash
# check.sh
# The lab's checks, from a terminal
# Course kit, lab 3
#
#   BENCH_STUB=1 bash kit/lab-03/check.sh            # the worked example; all ten pass
#   BENCH_STUB=bad bash kit/lab-03/check.sh          # a folder broken on purpose; it must fail
#   bash kit/lab-03/check.sh path/to/your/lab/folder # yours
#
# Runs check.py, which prints one PASS or FAIL line per check, C1 to C10.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${PYTHON:-python3}" "$HERE/check.py" "$@"
