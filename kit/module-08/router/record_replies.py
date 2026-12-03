# record_replies.py
# Ask a live model all 20 questions and save its replies for stub mode
# Course kit, module 8
#
# Topic: Send each question to the right model
#
# stub_replies.csv lets you run the router with no model and no key. This script
# makes that file. Run it once per model, from this folder:
#   python record_replies.py granite4:3b                # needs Ollama, 20 calls
#   python record_replies.py gemini-flash-lite-latest   # needs GEMINI_API_KEY, 20 calls
# It replaces only the rows of the model you name, and marks them "live".

# 0. SETUP ###################################

import sys  # for the model's name
from datetime import date  # for the note in the file's first line

import pandas as pd  # for the questions and the replies

from ask import HERE, LAST_LINE, SMALL, call_big, call_small  # the same calls router.py makes
import time  # for the stopwatch

MODEL = sys.argv[1]
FILE = HERE / "stub_replies.csv"


# 1. ASK #################################

def record(row):
    start = time.time()
    reply, t_in, t_out = (call_small if MODEL == SMALL else call_big)(row["question"] + LAST_LINE)
    print(f"{row['id']:>2} {time.time() - start:5.1f} s", flush=True)
    return pd.Series({"model": MODEL, "id": row["id"], "source": "live", "seconds": round(time.time() - start, 2),
                      "tokens_in": t_in, "tokens_out": t_out, "reply": reply.strip()})


questions = pd.read_csv(HERE / "questions.csv")
if MODEL == SMALL:
    call_small("Say ready.")  # load the model first, so question 1 does not pay for it
new = questions.apply(record, axis=1)


# 2. SAVE #################################

old = pd.read_csv(FILE, skiprows=1) if FILE.exists() else new.head(0)
both = pd.concat([old[old["model"] != MODEL], new]).sort_values(["model", "id"], ascending=[False, True])
fake = sorted(both.loc[both["source"] != "live", "model"].unique())
note = (f"# Replies saved {date.today()}. Rows marked live are what the model really said. "
        + (f"FAKE DATA: every row of {', '.join(fake)} was written by hand and its times are made up." if fake
           else "Every row is live."))
with open(FILE, "w", encoding="utf-8", newline="") as f:
    f.write(note + "\n")
    both.to_csv(f, index=False, lineterminator="\n")
print("wrote", FILE)
