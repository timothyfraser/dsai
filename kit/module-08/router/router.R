#' @name router.R
#' @title Read a question, decide what it needs, and send it to the model you picked for that need
#' @description
#' Pairs with router.py
#' Course kit, module 8
#'
#' Your decisions are in routes.csv, not in this code. Each row of routes.csv is
#' one kind of question: the words that give it away, the model it goes to, and why.
#'
#' Run it from this folder:
#'   ROUTER_STUB=1 Rscript router.R   # no model: reads stub_replies.csv
#'   Rscript router.R                 # live: Ollama with granite4:3b, and GEMINI_API_KEY set
#' Writes runs.csv and summary.csv, the same files router.py writes, so check_router.py checks either.

# 0. SETUP ###################################

library(dplyr) # for the tables
library(purrr) # for running route() and ask() on every row
library(readr) # for reading and writing CSVs
source("ask.R") # the kit's model calls and marking

OUT = Sys.getenv("ROUTER_OUT", ".") # where runs.csv and summary.csv go
questions = read_csv("questions.csv", show_col_types = FALSE)
routes = read_csv("routes.csv", show_col_types = FALSE)

# 1. THE ROUTER #################################

# Return the kind of a question, from its words alone
route = function(question) {
  # Keep the rows whose pattern appears in the question, then take the first one.
  # So the order of routes.csv matters: the top row wins a tie.
  routes %>% filter(str_detect(question, regex(pattern, ignore_case = TRUE))) %>% slice(1) %>% pull(kind)
}

# 2. TWO STRATEGIES #################################

# The router never sees the needs column. That is the answer key, and it is for scoring only.
picked = questions %>% mutate(kind = map_chr(question, route))
# The join turns a kind into a model.
routed = picked %>% left_join(routes %>% select(kind, model), by = "kind") %>% mutate(strategy = "routed")
# The plan to beat: one big model for everything.
big = picked %>% mutate(model = BIG, strategy = "big")

runs = bind_rows(routed, big) %>% arrange(strategy, id) %>%
  mutate(got = pmap(list(model, id, question), ask)) %>%
  tidyr::unnest(got) %>%
  mutate(correct = is_correct(answer, pass_if))

# 3. SCORE #################################

runs %>% select(id, strategy, kind, model, seconds, tokens, cost_usd, correct, answer) %>%
  write_csv(file.path(OUT, "runs.csv"))

summary = runs %>% group_by(strategy) %>%
  summarize(questions = n(), correct = sum(correct), seconds = sum(seconds),
            tokens = sum(tokens), cost_usd = sum(cost_usd))
summary %>% write_csv(file.path(OUT, "summary.csv"))
print(summary)

# Where did each kind win or lose? This table is the one to argue from.
runs %>% group_by(needs, strategy) %>%
  summarize(correct = sum(correct), seconds = sum(seconds), cost_usd = sum(cost_usd), .groups = "drop") %>%
  print()

# The questions the router misread. Read each one and say what fooled it.
wrong = picked %>% filter(kind != needs)
cat(sprintf("\nRight kind for %d of %d questions. Misread:\n", nrow(picked) - nrow(wrong), nrow(picked)))
wrong %>% select(id, needs, kind) %>% print()
