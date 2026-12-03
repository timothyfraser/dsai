#' @name ask.R
#' @title ask(): send one question to one model, and keep the time, the tokens and the cost
#' @description
#' Pairs with ask.py
#' Course kit, module 8
#'
#' router.R sources this file. ROUTER_STUB=1 reads stub_replies.csv instead of
#' calling a model; the first line of that file says where its replies came from.

# If you haven't already, install these packages...
# install.packages(c("httr2", "dplyr", "readr", "stringr"))

library(dplyr) # for the recorded replies
library(httr2) # for calling Ollama and Gemini
library(readr) # for reading CSVs
library(stringr) # for finding the answer line and applying the pass rule

STUB = Sys.getenv("ROUTER_STUB") != ""
SMALL = "granite4:3b"; BIG = "gemini-flash-lite-latest"

# Dollars per million tokens, going in and coming out. The local model has no bill.
# Google's free tier charges nothing. We use the PAID price, because that is
# what a system with real users would pay. These are Gemini 3.5 Flash-Lite's
# prices, read December 2026. Check them before you trust them:
# https://ai.google.dev/gemini-api/docs/pricing
PRICE = tibble(model = c(SMALL, BIG), price_in = c(0, 0.30), price_out = c(0, 2.50))

# The same last line is asked of every model, so one rule can mark them all.
LAST_LINE = "\n\nEnd your reply with one line that starts with ANSWER: and holds only the answer."

# 1. CALL A MODEL #################################

call_small = function(prompt) {
  out = request("http://localhost:11434/api/generate") %>%
    req_body_json(list(model = SMALL, prompt = prompt, stream = FALSE, options = list(temperature = 0))) %>%
    req_perform() %>% resp_body_json()
  tibble(reply = out$response, tokens_in = out$prompt_eval_count, tokens_out = out$eval_count)
}

call_big = function(prompt) {
  out = request(paste0("https://generativelanguage.googleapis.com/v1beta/models/", BIG, ":generateContent")) %>%
    req_headers(`x-goog-api-key` = Sys.getenv("GEMINI_API_KEY")) %>%
    req_body_json(list(contents = list(list(parts = list(list(text = prompt)))),
                       generationConfig = list(temperature = 0))) %>%
    req_perform() %>% resp_body_json()
  used = out$usageMetadata
  # Everything that is not the prompt is billed as output, including hidden thinking.
  tibble(reply = out$candidates[[1]]$content$parts[[1]]$text,
         tokens_in = used$promptTokenCount, tokens_out = used$totalTokenCount - used$promptTokenCount)
}

# Send one question to one model. Returns one row: the reply, seconds, tokens and cost.
ask = function(model, id, question) {
  if (STUB) {
    said = STUB_REPLIES %>% filter(model == !!model, id == !!id)
  } else {
    start = Sys.time()
    said = (if (model == SMALL) call_small else call_big)(paste0(question, LAST_LINE))
    said$seconds = round(as.numeric(difftime(Sys.time(), start, units = "secs")), 2)
  }
  price = PRICE %>% filter(model == !!model)
  said %>% transmute(answer = answer_line(reply), seconds, tokens = tokens_in + tokens_out,
                     cost_usd = round((tokens_in * price$price_in + tokens_out * price$price_out) / 1e6, 8))
}

# 2. MARK A REPLY #################################

# What comes after the last ANSWER:, on one line. Empty if the model did not write one.
answer_line = function(reply) {
  if_else(str_detect(reply, "ANSWER:"), str_squish(str_remove(reply, "(?s)^.*ANSWER:")), "")
}

# TRUE when the answer line matches the question's pass rule
is_correct = function(answer, pass_if) str_detect(answer, regex(pass_if, ignore_case = TRUE))

if (STUB) { # line 1 of the file says where the replies came from, so skip it
  STUB_REPLIES = read_csv("stub_replies.csv", skip = 1, show_col_types = FALSE)
} else if (file.exists(".env")) {
  readRenviron(".env") # only needed if your key lives in .env
}
