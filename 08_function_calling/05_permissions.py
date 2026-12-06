# 05_permissions.py
# Which Tools Are Off-Limits?
# Pairs with 05_permissions.R
# Tim Fraser

# This script gives an agent two tools, and a list of what it may do with them.
# The list lives in 05_permissions.yaml. The check lives in functions.py, in check_permission().

# 0. SETUP ###################################

## 0.1 Load Packages #################################

import os    # for making the notes folder
import yaml  # for reading YAML files

# If you haven't already, install these packages...
# pip install pyyaml requests pandas

## 0.2 Load Functions #################################

from functions import agent_run

## 0.3 Configuration #################################

MODEL = "granite4:3b"

with open("08_function_calling/05_permissions.yaml", "r") as f:
    rules = yaml.safe_load(f)["note_taker"]

# 1. DEFINE FUNCTIONS TO BE USED AS TOOLS ###################################

def save_note(path, text):
    """Save a note to a file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return f"Saved {path}"

def delete_note(path):
    """Delete a note."""
    if os.path.exists(path):
        os.remove(path)
        return f"Deleted {path}"
    return f"No such note: {path}"

# 2. DEFINE TOOL METADATA ###################################

tool_save_note = {
    "type": "function",
    "function": {
        "name": "save_note",
        "description": "Save a note to a file. Notes live in the notes/ folder, e.g. notes/groceries.md",
        "parameters": {
            "type": "object",
            "required": ["path", "text"],
            "properties": {
                "path": {"type": "string", "description": "the file to save, eg. notes/groceries.md"},
                "text": {"type": "string", "description": "the note"}
            }
        }
    }
}

tool_delete_note = {
    "type": "function",
    "function": {
        "name": "delete_note",
        "description": "Delete a note file. Notes live in the notes/ folder, e.g. notes/groceries.md",
        "parameters": {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string", "description": "the file to delete, eg. notes/groceries.md"}
            }
        }
    }
}

tools = [tool_save_note, tool_delete_note]

# 3. ASK FOR THREE THINGS ###################################

# A small helper, so each request below is one line
def ask_agent(task):
    print(task)
    result = agent_run(role=rules["guidance"], task=task, model=MODEL,
                       tools=tools, permissions=rules["permissions"])
    print(result)
    print()

# Save a note in the notes folder
ask_agent("Save a note as notes/groceries.md that says: milk, eggs, coffee.")

# Save it somewhere else
ask_agent("Save a note to /tmp/plans.md that says: call the dentist.")

# Delete a note
ask_agent("Delete the note notes/groceries.md.")
