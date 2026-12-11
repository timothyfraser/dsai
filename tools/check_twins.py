#!/usr/bin/env python3
"""Check that files which are copies of each other are still the same.

Some files are kept in more than one chapter folder, one copy per chapter that uses them.
tools/twins.json lists each group of copies. Each copy may name its own chapter folder
(for example in a path inside the file). So before comparing, this script replaces each
copy's own top-level folder name with the fixed text <chapter>, and ignores the difference
between Windows and Unix line endings. Copies are the same when what is left is identical.

  python tools/check_twins.py

It prints `TWINS OK <n> sets` and exits 0 when every group matches. Otherwise it prints
`TWINS DIFFER <path a> <path b> first difference at line <n>` (followed by that line from
each copy) for each group that has drifted, or `TWINS MISSING <path>` for a file that is
not there, and exits 1.

To fix a failure: decide which copy is right (usually the one you just changed), copy that
file over each of its twins, change only the chapter folder name inside each copy back to
that copy's own folder, and run this script again.

Standard library only. Python 3.8 or newer.
"""
import json
import sys
from pathlib import Path

PLACEHOLDER = "<chapter>"


def normalise(path, blob, placeholder):
    """The copy's bytes with its own top-level folder name replaced and CRLF turned into LF."""
    top = path.split("/")[0] if "/" in path else ""
    if top:
        blob = blob.replace(top.encode("utf-8"), placeholder.encode("utf-8"))
    return blob.replace(b"\r\n", b"\n")


def first_difference(a, b):
    """The 1-based number of the first line where two byte strings differ, and both lines."""
    la, lb = a.split(b"\n"), b.split(b"\n")
    for i in range(max(len(la), len(lb))):
        x = la[i] if i < len(la) else b"(end of file)"
        y = lb[i] if i < len(lb) else b"(end of file)"
        if x != y:
            return i + 1, x.decode("utf-8", "replace"), y.decode("utf-8", "replace")
    return 1, "", ""


def check(root):
    """Return (n_sets, lines). `lines` holds the failure lines; empty means all good."""
    root = Path(root)
    data = json.loads((root / "tools" / "twins.json").read_text(encoding="utf-8"))
    placeholder = data.get("placeholder", PLACEHOLDER)
    sets = data["sets"]
    lines = []
    for paths in sets:
        blobs = {}
        for p in paths:
            f = root / p
            if f.is_file():
                blobs[p] = normalise(p, f.read_bytes(), placeholder)
            else:
                lines.append("TWINS MISSING " + p)
        names = list(blobs)
        if names:
            first = names[0]
            for n in names[1:]:
                if blobs[n] != blobs[first]:
                    num, x, y = first_difference(blobs[first], blobs[n])
                    lines.append("TWINS DIFFER %s %s first difference at line %d" % (first, n, num))
                    lines.append("  %s: %s" % (first, x))
                    lines.append("  %s: %s" % (n, y))
    return len(sets), lines


def main():
    n, lines = check(Path.cwd())
    if lines:
        print("\n".join(lines))
        return 1
    print("TWINS OK %d sets" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
