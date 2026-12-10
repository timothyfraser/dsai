#' @name bench.R
#' @title Run the ten fixed prompts on this machine and write one row per prompt per run
#' @description
#' Pairs with bench.py. Course kit, lab 3.
#' Topic: Fit a model to the board and measure it.
#' Empties the model from memory, then sends the ten prompts in prompts.csv three times
#' each to a local Ollama model. The first row is the cold start; every later row is warm.
#' Adds this machine's thirty rows to bench.csv, replacing any it wrote before.
#'
#' Run it from your lab folder:
#'   Rscript bench.R laptop-a                  # live: needs `ollama pull granite4:3b`
#'   BENCH_STUB=1 Rscript bench.R laptop-a     # stub: made-up numbers, no model, any laptop

# 0. SETUP ###################################

# If you haven't already, install these packages...
# install.packages(c("dplyr", "readr", "tidyr", "purrr", "httr2"))
library(dplyr)  # for data wrangling
library(readr)  # for reading and writing CSVs
library(tidyr)  # for the grid of prompts and runs
library(purrr)  # for sending each prompt in turn
library(httr2)  # for talking to Ollama

args = commandArgs(trailingOnly = TRUE)
MACHINE = if (length(args) > 0) args[1] else Sys.getenv("BENCH_MACHINE", "laptop")
OUT = if (length(args) > 1) args[2] else "bench.csv"
MODEL = Sys.getenv("BENCH_MODEL", "granite4:3b")
HOST = Sys.getenv("OLLAMA_HOST", "http://localhost:11434")
STUB = Sys.getenv("BENCH_STUB") != ""
HERE = dirname(sub("--file=", "", grep("--file=", commandArgs(), value = TRUE)[1]))
RUNS = 3

# 1. THE GRID: TEN PROMPTS TIMES THREE RUNS ###################################

prompts = read_csv(file.path(HERE, "prompts.csv"), show_col_types = FALSE)
grid = expand_grid(run = 1:RUNS, prompts) %>%   # every prompt in every run
  arrange(run, prompt_id) %>%
  mutate(machine = MACHINE, cold = row_number() == 1)  # only the first answer waits for the load

# 2. MEASURE ###################################

ask = function(prompt) {
  r = request(paste0(HOST, "/api/generate")) %>%
    req_body_json(list(model = MODEL, prompt = prompt, stream = FALSE,
                       options = list(temperature = 0, seed = 1, num_predict = 64))) %>%
    req_timeout(600) %>% req_perform() %>% resp_body_json()
  loaded = request(paste0(HOST, "/api/ps")) %>% req_perform() %>% resp_body_json()
  # Ollama reports durations in nanoseconds: divide by 1e9 for seconds.
  # It counts word-pieces (tokens), not words; we call them words, as the course does.
  tibble(
    first_word_s = (coalesce(r$load_duration, 0) + r$prompt_eval_duration) / 1e9,
    words_per_s = r$eval_count / (r$eval_duration / 1e9),
    memory_gb = sum(map_dbl(loaded$models, "size")) / 1e9
  )
}

if (STUB) {
  # Made-up numbers shaped like a laptop or a Pi 5, so the rest of the lab runs anywhere.
  set.seed(sum(utf8ToInt(MACHINE)))
  slow = grepl("pi", tolower(MACHINE))
  n = nrow(grid)
  measures = tibble(
    first_word_s = if_else(grid$cold, if (slow) 24 else 6, if (slow) 1.8 else 0.25) * rnorm(n, 1, 0.05),
    words_per_s = (if (slow) 4.6 else 30) * rnorm(n, 1, 0.05),
    memory_gb = 3.1 + rnorm(n, 0, 0.02)
  )
} else {
  # Empty memory first, so run one is a true cold start (keep_alive 0 unloads the model).
  request(paste0(HOST, "/api/generate")) %>%
    req_body_json(list(model = MODEL, keep_alive = 0)) %>% req_perform()
  measures = map(grid$prompt, ask) %>% bind_rows()
}

# 3. WRITE ###################################

rows = bind_cols(grid, measures) %>%
  mutate(cold = if_else(cold, "TRUE", "FALSE"),
         first_word_s = round(first_word_s, 3), words_per_s = round(words_per_s, 2),
         memory_gb = round(memory_gb, 2)) %>%
  select(machine, prompt_id, run, cold, first_word_s, words_per_s, memory_gb) %>%
  mutate(across(everything(), as.character))
old = if (file.exists(OUT)) read_csv(OUT, col_types = cols(.default = "c")) else NULL
# a re-run replaces this machine's rows
bind_rows(if (is.null(old)) NULL else filter(old, machine != MACHINE), rows) %>% write_csv(OUT)
cat("wrote", nrow(rows), "rows for", MACHINE, "to", OUT, "\n")
