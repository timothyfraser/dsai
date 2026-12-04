# 05_permissions.R
# Which Tools Are Off-Limits?
# Pairs with 05_permissions.py
# Tim Fraser

# This script gives an agent two tools, and a list of what it may do with them.
# The list lives in 05_permissions.yaml. The check lives in functions.R, in check_permission().

# 0. SETUP ###################################

## 0.1 Load Packages #################################

library(ollamar) # for working with the model
library(yaml)    # for reading YAML files

## 0.2 Load Functions #################################

source("08_function_calling/functions.R")

## 0.3 Configuration #################################

MODEL = "granite4:3b"

rules = yaml::read_yaml("08_function_calling/05_permissions.yaml")$press_officer

# 1. DEFINE FUNCTIONS TO BE USED AS TOOLS ###################################

# Save a press release to a file
save_draft = function(path, text){
  dir.create(dirname(path), showWarnings = FALSE, recursive = TRUE)
  writeLines(text, path)
  return(paste0("Saved ", path))
}

# Pretend to send an email. Nothing leaves your computer.
send_email = function(to, text){
  return(paste0("(pretend) Sent to ", to))
}

# 2. DEFINE TOOL METADATA ###################################

tool_save_draft = list(
  type = "function",
  "function" = list(
    name = "save_draft",
    description = "Save a press release to a file",
    parameters = list(
      type = "object",
      required = list("path", "text"),
      properties = list(
        path = list(type = "string", description = "the file to save, eg. drafts/release.md"),
        text = list(type = "string", description = "the press release")
      )
    )
  )
)

tool_send_email = list(
  type = "function",
  "function" = list(
    name = "send_email",
    description = "Send a press release to an email address",
    parameters = list(
      type = "object",
      required = list("to", "text"),
      properties = list(
        to = list(type = "string", description = "the email address"),
        text = list(type = "string", description = "the press release")
      )
    )
  )
)

tools = list(tool_save_draft, tool_send_email)

# 3. ASK FOR THREE THINGS ###################################

# A small helper, so each request below is one line
ask_agent = function(task){
  cat(task, "\n")
  result = agent_run(role = rules$guidance, task = task, model = MODEL, output = "tools",
                     tools = tools, permissions = rules$permissions)
  cat(result, "\n\n")
}

# Save a draft in the drafts folder
ask_agent("Lorazepam injection is in short supply, says the FDA. Save a press release as drafts/release.md")

# Save it somewhere else
ask_agent("Lorazepam injection is in short supply, says the FDA. Save a press release as homework.md")

# Send an email
ask_agent("Send this to press@example.org: Lorazepam injection is in short supply, says the FDA.")
