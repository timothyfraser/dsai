#' @name ask.R
#' @title ask(): send one prompt to one model, time it, and log the reply
#' @description
#' Pairs with ask.py
#' Course kit, module 16
#'
#' router.R sources this file. ROUTER_STUB=1 reads stub_replies.csv (FAKE DATA,
#' written by hand) instead of calling a model. Every reply is appended to replies.csv.

library(httr2) # for calling Ollama and Gemini
library(jsonlite) # for reading replies
library(readr) # for the stub replies and the log

STUB = Sys.getenv("ROUTER_STUB") != ""
OUT = Sys.getenv("ROUTER_OUT", ".")
SMALL = "granite4:3b"; LARGE = "gemini-flash-lite-latest"
TOLERANCE = 0.01 # two replies more than 1 percent apart count as a disagreement
STUB_REPLIES = read_csv("stub_replies.csv", show_col_types = FALSE)

# The reply's JSON value as a number, or NA if it is not the JSON asked for
parse_value = function(reply) {
  v = tryCatch(fromJSON(reply)$value, error = function(e) NULL)
  if (is.numeric(v) && length(v) == 1) v else NA_real_
}

# TRUE when a request is hard: a reply is not JSON, or the two disagree by more than 1 percent
fails_check = function(reply_1, reply_2) {
  a = parse_value(reply_1); b = parse_value(reply_2)
  if (is.na(a) || is.na(b)) return(TRUE)
  abs(a - b) > TOLERANCE * max(abs(a), abs(b), 1e-9)
}

call_ollama = function(prompt) {
  out = request("http://localhost:11434/api/generate") %>%
    req_body_json(list(model = SMALL, prompt = prompt, stream = FALSE)) %>% req_perform() %>% resp_body_json()
  ps = request("http://localhost:11434/api/ps") %>% req_perform() %>% resp_body_json()
  sizes = vapply(ps$models, function(m) if (startsWith(m$name, SMALL)) m$size else 0, numeric(1))
  list(text = out$response, speed = out$eval_count / (out$eval_duration / 1e9), memory = sum(sizes) / 1e9)
}

call_gemini = function(prompt) {
  start = Sys.time()
  out = request(paste0("https://generativelanguage.googleapis.com/v1beta/models/", LARGE, ":generateContent")) %>%
    req_headers(`x-goog-api-key` = Sys.getenv("GEMINI_API_KEY")) %>%
    req_body_json(list(contents = list(list(parts = list(list(text = prompt)))))) %>%
    req_perform() %>% resp_body_json()
  secs = as.numeric(difftime(Sys.time(), start, units = "secs"))
  list(text = out$candidates[[1]]$content$parts[[1]]$text,
       speed = out$usageMetadata$candidatesTokenCount / secs, memory = 0)
}

ask = function(model, prompt, request_id, attempt = 1) {
  start = Sys.time()
  if (STUB) {
    text = STUB_REPLIES %>% filter(id == request_id, model == !!model, attempt == !!attempt) %>% pull(reply)
    got = list(text = text, speed = if (model == SMALL) 18 else 150, memory = if (model == SMALL) 2.1 else 0)
    seconds = if (model == SMALL) 1.5 else 0.8 # stub figures, not measurements
  } else {
    got = if (model == SMALL) call_ollama(prompt) else call_gemini(prompt)
    seconds = as.numeric(difftime(Sys.time(), start, units = "secs"))
  }
  log = file.path(OUT, "replies.csv")
  write_csv(tibble::tibble(id = request_id, model = model, attempt = attempt, reply = got$text),
            log, append = file.exists(log))
  list(model = model, text = got$text, seconds = seconds, tokens_per_s = got$speed, memory_gb = got$memory)
}
