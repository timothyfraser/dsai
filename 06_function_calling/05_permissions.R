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

source("06_function_calling/functions.R")

## 0.3 Configuration #################################

MODEL = "granite4:3b"

rules = yaml::read_yaml("06_function_calling/05_permissions.yaml")$note_taker

# 1. DEFINE FUNCTIONS TO BE USED AS TOOLS ###################################

# Save a note to a file
save_note = function(path, text){
  dir.create(dirname(path), showWarnings = FALSE, recursive = TRUE)
  writeLines(text, path)
  return(paste0("Saved ", path))
}

# Delete a note
delete_note = function(path){
  if(file.exists(path)){
    file.remove(path)
    return(paste0("Deleted ", path))
  }
  return(paste0("No such note: ", path))
}

# 2. DEFINE TOOL METADATA ###################################

tool_save_note = list(
  type = "function",
  "function" = list(
    name = "save_note",
    description = "Save a note to a file. Notes live in the notes/ folder, e.g. notes/groceries.md",
    parameters = list(
      type = "object",
      required = list("path", "text"),
      properties = list(
        path = list(type = "string", description = "the file to save, eg. notes/groceries.md"),
        text = list(type = "string", description = "the note")
      )
    )
  )
)

tool_delete_note = list(
  type = "function",
  "function" = list(
    name = "delete_note",
    description = "Delete a note file. Notes live in the notes/ folder, e.g. notes/groceries.md",
    parameters = list(
      type = "object",
      required = list("path"),
      properties = list(
        path = list(type = "string", description = "the file to delete, eg. notes/groceries.md")
      )
    )
  )
)

tools = list(tool_save_note, tool_delete_note)

# 3. ASK FOR THREE THINGS ###################################

# A small helper, so each request below is one line
ask_agent = function(task){
  cat(task, "
")
  result = agent_run(role = rules$guidance, task = task, model = MODEL, output = "tools",
                     tools = tools, permissions = rules$permissions)
  cat(result, "

")
}

# Save a note in the notes folder
ask_agent("Save a note as notes/groceries.md that says: milk, eggs, coffee.")

# Save it somewhere else
ask_agent("Save a note to /tmp/plans.md that says: call the dentist.")

# Delete a note
ask_agent("Delete the note notes/groceries.md.")
