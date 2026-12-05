# test_permissions.R
# Checks the list in 05_permissions.yaml and the helper that enforces it. No model is needed.
# Run from the repo root: Rscript 08_function_calling/tests/test_permissions.R
# Tim Fraser

source("08_function_calling/functions.R")
rules = yaml::read_yaml("08_function_calling/05_permissions.yaml")$press_officer$permissions

tool = function(name, ...) { list(type = "function", "function" = list(name = name, parameters = list(type = "object", required = list(...)))) }
tools = list(tool("save_draft", "path", "text"), tool("send_email", "to", "text"), tool("read_news"))

# 1. The list gives the right answer for each call
stopifnot(
  check_permission("save_draft", list(path = "drafts/release.md"), tools, rules) == "allow",
  check_permission("save_draft", list(text = "words first", path = "drafts/release.md"), tools, rules) == "allow",
  check_permission("save_draft", list(path = "homework.md"), tools, rules) == "deny",
  check_permission("save_draft", list(path = "drafts/../homework.md"), tools, rules) == "deny",
  check_permission("save_draft", list(), tools, rules) == "deny",
  check_permission("send_email", list(to = "press@example.org"), tools, rules) == "ask",
  check_permission("read_news", list(), tools, rules) == "deny",
  check_permission("file.remove", list("homework.md"), tools, rules) == "deny",
  check_permission("save_draft", list(path = "./drafts/release.md"), tools, rules) == "allow",
  check_permission("save_draft", list(path = c("drafts/a.md", "C:/elsewhere.md")), tools, rules) == "deny",
  check_permission("save_draft", list(path = list("drafts/a.md", "/elsewhere.md")), tools, rules) == "deny",
  check_permission("save_draft", list(path = 7), tools, rules) == "deny",
  check_permission("save_draft", list(path = "C:/elsewhere.md"), tools, rules) == "deny"
)

# 1b. A shortcut inside drafts/ that leads outside is refused
here = getwd(); tmp = tempfile(); dir.create(file.path(tmp, "drafts"), recursive = TRUE); dir.create(file.path(tmp, "outside"))
setwd(tmp)
made = if(.Platform$OS.type == "windows") { Sys.junction(file.path(tmp, "outside"), file.path("drafts", "link")) } else { file.symlink(file.path(tmp, "outside"), file.path("drafts", "link")) }
if(isTRUE(made)) {
  stopifnot(check_permission("save_draft", list(path = "drafts/link/x.md"), tools, rules) == "deny",
            check_permission("save_draft", list(path = "drafts/link/new/x.md"), tools, rules) == "deny",
            check_permission("save_draft", list(path = "drafts/new/x.md"), tools, rules) == "allow",
            check_permission("save_draft", list(path = "drafts/x.md"), tools, rules) == "allow")
} else { cat("Skipped: cannot make a folder shortcut here.
") }
setwd(here); unlink(tmp, recursive = TRUE)

# 2. With no list, a tool that was never offered still does not run
stopifnot(
  check_permission("save_draft", list(path = "a"), tools) == "allow",
  check_permission("file.remove", list("homework.md"), tools) == "deny",
  check_permission("save_draft", list(path = "a"), tools, list(allow = NULL)) == "deny"
)

# 3. The helper obeys the check. The model's reply is made up here.
create_messages = function(...) { list(...) }
create_message = function(...) { list(...) }
MODEL = "none"
ran = character(0)
save_draft = function(path, text = "") { ran <<- c(ran, path); paste0("Saved ", path) }
answer = function(name, arguments) { chat <<- function(...) { list(list(name = name, arguments = arguments)) } }

answer("file.exists", list("README.md"))
stopifnot(agent_run(role = "", task = "", tools = tools) == "Not allowed: file.exists")
answer("save_draft", list(path = "homework.md"))
stopifnot(agent_run(role = "", task = "", tools = tools, permissions = rules) == "Not allowed: save_draft", length(ran) == 0)
answer("send_email", list(to = "press@example.org"))
stopifnot(agent_run(role = "", task = "", tools = tools, permissions = rules) == "Not allowed: send_email")
answer("save_draft", list(path = "drafts/a.md"))
stopifnot(agent_run(role = "", task = "", tools = tools, permissions = rules) == "Saved drafts/a.md", identical(ran, "drafts/a.md"))

cat("All permission checks pass.\n")
