# 05_permissions.py
# Which Tools Are Off-Limits?
# Pairs with 05_permissions.R
# Tim Fraser

# This script gives an agent two tools, and a list of what it may do with them.
# The list lives in 05_permissions.yaml. The check lives in functions.py, in check_permission().

# 0. SETUP ###################################

## 0.1 Load Packages #################################

import os    # for making the drafts folder
import yaml  # for reading YAML files

# If you haven't already, install these packages...
# pip install pyyaml requests pandas

## 0.2 Load Functions #################################

from functions import agent_run

## 0.3 Configuration #################################

MODEL = "granite4:3b"

with open("08_function_calling/05_permissions.yaml", "r") as f:
    rules = yaml.safe_load(f)["press_officer"]

# 1. DEFINE FUNCTIONS TO BE USED AS TOOLS ###################################

def save_draft(path, text):
    """Save a press release to a file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return f"Saved {path}"

def send_email(to, text):
    """Pretend to send an email. Nothing leaves your computer."""
    return f"(pretend) Sent to {to}"

# 2. DEFINE TOOL METADATA ###################################

tool_save_draft = {
    "type": "function",
    "function": {
        "name": "save_draft",
        "description": "Save a press release to a file",
        "parameters": {
            "type": "object",
            "required": ["path", "text"],
            "properties": {
                "path": {"type": "string", "description": "the file to save, eg. drafts/release.md"},
                "text": {"type": "string", "description": "the press release"}
            }
        }
    }
}

tool_send_email = {
    "type": "function",
    "function": {
        "name": "send_email",
        "description": "Send a press release to an email address",
        "parameters": {
            "type": "object",
            "required": ["to", "text"],
            "properties": {
                "to": {"type": "string", "description": "the email address"},
                "text": {"type": "string", "description": "the press release"}
            }
        }
    }
}

tools = [tool_save_draft, tool_send_email]

# 3. ASK FOR THREE THINGS ###################################

# A small helper, so each request below is one line
def ask_agent(task):
    print(task)
    result = agent_run(role=rules["guidance"], task=task, model=MODEL,
                       tools=tools, permissions=rules["permissions"])
    print(result)
    print()

# Save a draft in the drafts folder
ask_agent("Lorazepam injection is in short supply, says the FDA. Save a press release as drafts/release.md")

# Save it somewhere else
ask_agent("Lorazepam injection is in short supply, says the FDA. Save a press release as homework.md")

# Send an email
ask_agent("Send this to press@example.org: Lorazepam injection is in short supply, says the FDA.")
