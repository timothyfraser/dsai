# 03_voice_note_to_work_order.py
# The flawed example: a team's pipeline that left a cloud call in the path.
# Course kit, lab 6
#
# It runs the kit's own pipeline, so Module 18's stub checks still pass.
# The address below is what C1 catches: with the network off, this line is a failure.

import runpy
from pathlib import Path

CLOUD_TRANSCRIBE_URL = "https://api.example.com/v1/audio/transcriptions"  # the flaw

runpy.run_path(str(Path(__file__).resolve().parents[3] / "module-18" / "03_voice_note_to_work_order.py"),
               run_name="__main__")
