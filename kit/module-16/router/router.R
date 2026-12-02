#' @name router.R
#' @title Try the small model first; send a request to the larger model only when the small one fails
#' @description
#' Pairs with router.py
#' Course kit, module 16
#'
#' Run it from this folder:
#'   ROUTER_STUB=1 Rscript router.R   # no model: reads stub_replies.csv
#'   Rscript router.R                 # live: Ollama with granite4:3b, and GEMINI_API_KEY set
#' Writes runs.csv and replies.csv, the same files router.py writes, so check_router.py checks either.

library(dplyr) # for the data frame
library(purrr) # for running route() over every row
library(readr) # for reading and writing CSVs
source("ask.R") # the kit's ask() and run-time check

requests = read_csv("requests.csv", show_col_types = FALSE)

route = function(id, prompt, ...) {
  # Ask the small model twice; the second answer is what lets us spot a guess
  a = ask(SMALL, prompt, id, 1); b = ask(SMALL, prompt, id, 2)
  # Hard: a reply is not the JSON asked for, or the two answers differ by more than 1 percent
  escalated = fails_check(a$text, b$text)
  final = if (escalated) ask(LARGE, prompt, id, 1) else a
  tibble(id = id, model = final$model, escalated = escalated,
         seconds = a$seconds + b$seconds + if (escalated) final$seconds else 0,
         tokens_per_s = final$tokens_per_s, memory_gb = final$memory_gb)
}

runs = requests %>% pmap_dfr(route)
write_csv(runs, file.path(OUT, "runs.csv"))
runs %>% group_by(model) %>%
  summarize(requests = n(), seconds = mean(seconds), tokens_per_s = mean(tokens_per_s), memory_gb = max(memory_gb)) %>%
  print()
cat(sprintf("escalation rate: %.2f\n", mean(runs$escalated)))
