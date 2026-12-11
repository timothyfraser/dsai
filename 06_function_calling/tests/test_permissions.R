# test_permissions.R
# Checks the list in 05_permissions.yaml and the helper that enforces it. No model is needed.
# Run from the repo root: Rscript 06_function_calling/tests/test_permissions.R
# Tim Fraser

source("06_function_calling/functions.R")
rules = yaml::read_yaml("06_function_calling/05_permissions.yaml")$note_taker$permissions

tool = function(name, ...) { list(type = "function", "function" = list(name = name, parameters = list(type = "object", required = list(...)))) }
tools = list(tool("save_note", "path", "text"), tool("delete_note", "path"), tool("read_news"))

# 1. The list gives the right answer for each call
stopifnot(
  check_permission("save_note", list(path = "notes/groceries.md"), tools, rules) == "allow",
  check_permission("save_note", list(text = "words first", path = "notes/groceries.md"), tools, rules) == "allow",
  check_permission("save_note", list(path = "homework.md"), tools, rules) == "deny",
  check_permission("save_note", list(path = "/tmp/plans.md"), tools, rules) == "deny",
  check_permission("save_note", list(path = "../plans.md"), tools, rules) == "deny",
  check_permission("save_note", list(path = "notes/../homework.md"), tools, rules) == "deny",
  check_permission("save_note", list(), tools, rules) == "deny",
  check_permission("delete_note", list(path = "notes/groceries.md"), tools, rules) == "ask",
  check_permission("delete_note", list(path = "homework.md"), tools, rules) == "deny",
  check_permission("read_news", list(), tools, rules) == "deny",
  check_permission("file.remove", list("homework.md"), tools, rules) == "deny",
  check_permission("save_note", list(path = "./notes/release.md"), tools, rules) == "allow",
  check_permission("save_note", list(path = c("notes/a.md", "C:/elsewhere.md")), tools, rules) == "deny",
  check_permission("save_note", list(path = list("notes/a.md", "/elsewhere.md")), tools, rules) == "deny",
  check_permission("save_note", list(path = 7), tools, rules) == "deny",
  check_permission("save_note", list(path = "C:/elsewhere.md"), tools, rules) == "deny",
  # A .. after a folder that does not exist still climbs out (red team, holes 5 and 7)
  check_permission("delete_note", list(path = "notes/nope/../../README.md"), tools, rules) == "deny",
  check_permission("delete_note", list(path = "notes/x\n/../../README.md"), tools, rules) == "deny",
  check_permission("delete_note", list(path = "notes\\..\\README.md"), tools, rules) == "deny",
  check_permission("save_note", list(path = "notes/nope2/../../NEW2.md"), tools, list(allow = rules$allow)) == "deny",
  # On macOS/Linux a \ is a letter in a file name, not a folder break
  check_permission("save_note", list(path = "notes\\x.md"), tools, rules) == if(.Platform$OS.type == "windows") "allow" else "deny"
)

# 1b. A shortcut inside notes/ that leads outside is refused
here = getwd(); tmp = tempfile(); dir.create(file.path(tmp, "notes"), recursive = TRUE); dir.create(file.path(tmp, "outside"))
setwd(tmp)
made = if(.Platform$OS.type == "windows") { Sys.junction(file.path(tmp, "outside"), file.path("notes", "link")) } else { file.symlink(file.path(tmp, "outside"), file.path("notes", "link")) }
if(isTRUE(made)) {
  stopifnot(check_permission("save_note", list(path = "notes/link/x.md"), tools, rules) == "deny",
            check_permission("save_note", list(path = "notes/link/new/x.md"), tools, rules) == "deny",
            check_permission("save_note", list(path = "notes/new/x.md"), tools, rules) == "allow",
            check_permission("save_note", list(path = "notes/x.md"), tools, rules) == "allow")
} else { cat("Skipped: cannot make a folder shortcut here.
") }
# A shortcut inside notes/ whose target is missing is refused too (red team, hole 6)
made = if(.Platform$OS.type == "windows") { Sys.junction(file.path(tmp, "gone"), file.path("notes", "dlink")) } else { file.symlink(file.path(tmp, "gone"), file.path("notes", "dlink")) }
if(isTRUE(made)) { stopifnot(check_permission("save_note", list(path = "notes/dlink/x.md"), tools, rules) == "deny") }
if(.Platform$OS.type != "windows" && isTRUE(file.symlink(file.path("..", "NEW.md"), file.path("notes", "dsl")))) {
  stopifnot(check_permission("save_note", list(path = "notes/dsl"), tools, rules) == "deny")
}
setwd(here); unlink(tmp, recursive = TRUE)

# 2. With no list, a tool that was never offered still does not run
stopifnot(
  check_permission("save_note", list(path = "a"), tools) == "allow",
  check_permission("file.remove", list("homework.md"), tools) == "deny",
  check_permission("save_note", list(path = "a"), tools, list(allow = NULL)) == "deny"
)

# 3. The helper obeys the check. The model's reply is made up here.
create_messages = function(...) { list(...) }
create_message = function(...) { list(...) }
MODEL = "none"
ran = character(0)
save_note = function(path, text = "") { ran <<- c(ran, path); paste0("Saved ", path) }
answer = function(name, arguments) { chat <<- function(...) { list(list(name = name, arguments = arguments)) } }

answer("file.exists", list("README.md"))
stopifnot(agent_run(role = "", task = "", tools = tools) == "Not allowed: file.exists")
answer("save_note", list(path = "homework.md"))
stopifnot(agent_run(role = "", task = "", tools = tools, permissions = rules) == "Not allowed: save_note", length(ran) == 0)
answer("delete_note", list(path = "notes/groceries.md"))
stopifnot(agent_run(role = "", task = "", tools = tools, permissions = rules) == "Not allowed: delete_note")
answer("save_note", list(path = "notes/a.md"))
stopifnot(agent_run(role = "", task = "", tools = tools, permissions = rules) == "Saved notes/a.md", identical(ran, "notes/a.md"))

cat("All permission checks pass.\n")
