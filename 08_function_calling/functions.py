# functions.py
# Function Calling Helper Functions
# Pairs with functions.R
# Tim Fraser

# This script contains functions used for multi-agent orchestration with function calling in Python.

# 0. SETUP ###################################

## 0.1 Load Packages #################################

import requests  # for HTTP requests
import json      # for working with JSON
import pandas as pd  # for data manipulation
import sys       # for stack frame inspection
import time      # for simple polling/retry
import fnmatch   # for matching a tool call to a rule, eg. save_draft(drafts/*)
import os        # for finding the real place a path leads

# If you haven't already, install these packages...
# pip install requests pandas

## 0.2 Configuration #################################

# Default model and Ollama connection
DEFAULT_MODEL = "granite4:3b"
PORT = 11434
OLLAMA_HOST = f"http://localhost:{PORT}"
CHAT_URL = f"{OLLAMA_HOST}/api/chat"
REQUEST_TIMEOUT = 300  # seconds; avoid hanging indefinitely on network/model issues
OLLAMA_TAGS_URL = f"{OLLAMA_HOST}/api/tags"


def ensure_ollama_available(max_wait_seconds: int = 15, poll_interval_seconds: float = 0.5) -> None:
    """
    Fail fast with a helpful message if Ollama isn't reachable.
    """
    deadline = time.time() + max_wait_seconds
    last_err = None
    while time.time() < deadline:
        try:
            r = requests.get(OLLAMA_TAGS_URL, timeout=5)
            if r.ok:
                return
        except Exception as e:
            last_err = e
        time.sleep(poll_interval_seconds)

    raise RuntimeError(
        "Ollama is not reachable at localhost:11434. "
        "Start it first with: `python 08_function_calling/01_ollama.py`.\n"
        f"Last error: {last_err}"
    )

# 1. PERMISSIONS ###################################

def check_permission(name, args, tools, permissions=None):
    """
    Decide what happens to one tool call: "allow", "ask" or "deny".
    
    Parameters:
    -----------
    name : str
        The name of the tool the model asked for
    args : dict
        The arguments the model asked for
    tools : list
        The tool metadata that was offered to the model
    permissions : dict, optional
        Lists of rules named 'allow', 'ask' and 'deny', plus a 'default'.
        If None, any tool that was offered may run.
    
    Returns:
    --------
    str
        "allow", "ask" or "deny"
    """
    
    # A tool that was never offered never runs
    offered = {tool["function"]["name"]: tool["function"] for tool in tools}
    if name not in offered:
        return "deny"
    if permissions is None:
        return "allow"
    
    # Write the call the way the rules do, eg. save_draft(drafts/release.md)
    # The part in brackets is the tool's first required input.
    required = offered[name]["parameters"].get("required", [])
    target = args.get(required[0], "") if required else ""
    # Only one plain piece of text can match a rule. A list, a number or nothing is refused.
    if not isinstance(target, str):
        return "deny"
    # Rules match the real place a path leads, after any shortcut or .. is followed,
    # written from the folder you run in: ./drafts/a.md and drafts/a.md are the same file.
    try:
        real = os.path.realpath(target)
        target = os.path.relpath(real)
    except ValueError:  # on another drive, on Windows
        return "deny"
    # A .. still left in the real path would climb out
    if ".." in real.split(os.sep):
        return "deny"
    # Only the system's own separator splits folders. On macOS/Linux a \ is a letter in a file name.
    target = target.replace(os.sep, "/")
    call = f"{name}({target})"
    
    # The strictest answer wins: deny, then ask, then allow
    for decision in ["deny", "ask", "allow"]:
        rules = permissions.get(decision) or []
        if any(fnmatch.fnmatchcase(call, rule) for rule in rules):
            return decision
    
    # No rule matched? Then the default.
    return permissions.get("default", "deny")


def ask_person(name, args):
    """Ask the person at the keyboard. If nobody is there to ask, the answer is no."""
    if not sys.stdin or not sys.stdin.isatty():
        print("Nobody is here to ask, so the answer is no.")
        return False
    try:
        reply = input(f"The agent wants to run {name} with {args}. Let it? (y/n) ")
    except EOFError:
        return False
    return reply.strip().lower() == "y"

# 2. AGENT FUNCTION ###################################

def agent(messages, model=DEFAULT_MODEL, output="text", tools=None, all=False, permissions=None):
    """
    Agent wrapper function that runs a single agent, with or without tools.
    
    Parameters:
    -----------
    messages : list
        List of message dictionaries with 'role' and 'content' keys.
        Must follow format: [{"role": "system", "content": "..."}, ...]
    model : str
        The model to be used for the agent (default: "granite4:3b")
    output : str
        The output format (default: "text")
    tools : list, optional
        List of tool metadata dictionaries for function calling
    all : bool
        If True, return all responses. If False, return only the last response.
    permissions : dict, optional
        What the agent may do. See check_permission().
    
    Returns:
    --------
    str or list
        The agent's response(s)
    """
    
    # If the agent has NO tools, perform a standard chat
    if tools is None:
        ensure_ollama_available()
        body = {
            "model": model,
            "messages": messages,
            "stream": False,
            # Token cap makes runtime more predictable for students' machines.
            "options": {"num_predict": 500},
        }
        
        response = requests.post(CHAT_URL, json=body, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        result = response.json()
        
        return result["message"]["content"]
    else:
        # If the agent has tools, perform a tool call
        ensure_ollama_available()
        body = {
            "model": model,
            "messages": messages,
            "tools": tools,
            "stream": False,
            "options": {"num_predict": 500},
        }
        
        response = requests.post(CHAT_URL, json=body, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        result = response.json()
        
        # For any given tool call, execute the tool call
        if "tool_calls" in result.get("message", {}):
            tool_calls = result["message"]["tool_calls"]
            for tool_call in tool_calls:
                # Execute the tool function
                # Note: Tool functions must be defined in the global scope
                func_name = tool_call["function"]["name"]
                raw_args = tool_call["function"].get("arguments", {})
                # Ollama may return tool arguments either as a JSON string or as an already-parsed dict.
                # Keep behavior consistent with the R examples (where arguments are already structured).
                func_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                
                # Check the call against the list before anything runs
                decision = check_permission(func_name, func_args, tools, permissions)
                if permissions is not None:
                    print(f"{func_name}: {decision}")
                if decision == "ask" and ask_person(func_name, func_args):
                    decision = "allow"
                if decision != "allow":
                    tool_call["output"] = f"Not allowed: {func_name}"
                    continue
                
                # Get the function from globals and execute it
                func = globals().get(func_name)
                # `agent()` lives in this module, but students typically define tool functions
                # in the *calling script* (e.g. `03_agents_with_function_calling.py`).
                # Search up the stack to find the function in caller globals.
                if func is None:
                    for depth in range(1, 6):  # reasonable small bound for examples
                        try:
                            frame = sys._getframe(depth)
                            func = frame.f_globals.get(func_name)
                            if func is not None:
                                break
                        except ValueError:
                            break
                if func:
                    tool_output = func(**func_args)
                    tool_call["output"] = tool_output
        
        if all:
            return result
        else:
            # When output="tools", return the tool_calls list with outputs
            # When output="text", return the last tool call output or message content
            if "tool_calls" in result.get("message", {}):
                if output == "tools":
                    return tool_calls
                else:
                    return tool_calls[-1].get("output", result["message"]["content"])
            return result["message"]["content"]


def agent_run(role, task, tools=None, output="text", model=DEFAULT_MODEL, permissions=None):
    """
    Run an agent with a specific role and task.
    
    Parameters:
    -----------
    role : str
        The system prompt defining the agent's role
    task : str
        The user message/task for the agent
    tools : list, optional
        List of tool metadata for function calling
    output : str
        Output format (default: "text")
    model : str
        Model to use (default: DEFAULT_MODEL)
    permissions : dict, optional
        What the agent may do. See check_permission().
    
    Returns:
    --------
    str
        The agent's response
    """
    
    # Define the messages to be sent to the agent
    messages = [
        {"role": "system", "content": role},
        {"role": "user", "content": task}
    ]
    
    # Run the agent
    resp = agent(messages=messages, model=model, output=output, tools=tools, permissions=permissions)
    return resp


# 3. DATA CONVERSION FUNCTION ###################################

def df_as_text(df):
    """
    Convert a pandas DataFrame to a markdown table string.
    
    Parameters:
    -----------
    df : pandas.DataFrame
        The DataFrame to convert to text
    
    Returns:
    --------
    str
        A markdown-formatted table string
    """
    
    # Convert DataFrame to markdown table
    # pandas to_markdown() method creates markdown tables
    tab = df.to_markdown(index=False)
    return tab
