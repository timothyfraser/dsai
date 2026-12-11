#' @name bucket_demo.R
#' @title Put one file in a private Supabase Storage bucket, list the bucket, and share the file by a signed link
#' @description
#' Pairs with bucket_demo.py. Course kit, module 22. Topic: Tables and buckets on Supabase.
#'
#' A bucket is a named folder of files in object storage. This script uploads one small file
#' that ships with the kit (saved/hourly_day-001.csv), lists what the bucket holds, then makes
#' a signed link: a web address for that one file that stops working after ten minutes.
#'
#' If you haven't already, install the packages...
#' install.packages(c("httr2", "jsonlite"))
#'
#' Run it from anywhere:
#'   Rscript 08_data_architecture/bucket_demo.R
#'
#' It reads two settings from the environment, never from this file:
#'   SUPABASE_URL   your project's address
#'   SUPABASE_KEY   the project's SECRET key (sb_secret_...). Server-side only.
#' No project yet? Leave them unset and the script runs in STUB mode: it prints every request
#' it would make, sends nothing, and exits 0.

# 0. SETUP ###################################

## 0.1 Load Packages #################################

library(httr2) # for HTTP requests to Supabase Storage
library(jsonlite) # for reading the bucket list

## 0.2 Configuration #################################

# Find this script's folder, so saved/ resolves wherever you run it from.
script_arg = grep("^--file=", commandArgs(FALSE), value = TRUE)
here = if (length(script_arg) == 1) dirname(normalizePath(sub("^--file=", "", script_arg))) else getwd()
for (dir in c(here, getwd(), "module-22", file.path("kit", "module-22"))) {
  if (file.exists(file.path(dir, "saved", "hourly_day-001.csv"))) { here = dir; break }
}

BUCKET = "team-files"
FILE = file.path(here, "saved", "hourly_day-001.csv")
NAME = "hourly/day-001.csv" # the file's name inside the bucket
EXPIRES_IN = 600 # seconds a signed link keeps working: ten minutes

SUPABASE_URL = Sys.getenv("SUPABASE_URL")
SUPABASE_KEY = Sys.getenv("SUPABASE_KEY")

# No address or no key means STUB mode: say so loudly, and send nothing.
STUB = SUPABASE_URL == "" || SUPABASE_KEY == ""
if (STUB) {
  cat(strrep("=", 60), "\n")
  cat("STUB MODE: SUPABASE_URL and SUPABASE_KEY are not set.\n")
  cat("Nothing is sent to Supabase. This prints what the script would do.\n")
  cat(strrep("=", 60), "\n")
}

if (!file.exists(FILE)) stop("No hourly_day-001.csv next to this script. Run it from the course repo.")
cat(NAME, ": ", file.size(FILE), " bytes\n", sep = "")

# Every request carries the key on the apikey header only: these keys are not JWTs, so
# Supabase rejects them as a Bearer token on the Authorization header.
storage_request = function(path, key = SUPABASE_KEY){
  request(paste0(SUPABASE_URL, "/storage/v1", path)) %>%
    req_headers("apikey" = key)
}

# 1. MAKE SURE THE BUCKET IS PRIVATE ###################################

# A public bucket serves every file to anyone who guesses the name. Ours is private.
if (STUB) {
  cat("STUB: would create bucket", BUCKET, "with public = FALSE, if it does not exist yet.\n")
} else {
  buckets = storage_request("/bucket") %>% req_perform() %>% resp_body_json()
  if (!BUCKET %in% sapply(buckets, function(b) b$name)) {
    storage_request("/bucket") %>%
      req_body_json(list(id = BUCKET, name = BUCKET, public = FALSE)) %>%
      req_perform()
    cat("Created private bucket", BUCKET, "\n")
  } else {
    cat("Bucket", BUCKET, "already exists.\n")
  }
}

# 2. UPLOAD THE FILE ###################################

# The file goes in whole. Nobody asks questions about its rows here; they read it or hand it over.
# x-upsert: true replaces a file of the same name, so a second run does not fail.
if (STUB) {
  cat("STUB: would POST ", basename(FILE), " to /storage/v1/object/", BUCKET, "/", NAME, "\n", sep = "")
} else {
  storage_request(paste0("/object/", BUCKET, "/", NAME)) %>%
    req_headers(`x-upsert` = "true") %>%
    req_body_multipart(file = curl::form_file(FILE, type = "text/csv")) %>%
    req_perform()
  cat("Uploaded", NAME, "\n")
}

# 3. LIST WHAT THE BUCKET HOLDS ###################################

if (STUB) {
  cat("STUB: would POST to /storage/v1/object/list/", BUCKET, " with prefix = hourly\n", sep = "")
  cat("      and print one line per file, here:", NAME, "\n")
} else {
  files = storage_request(paste0("/object/list/", BUCKET)) %>%
    req_body_json(list(prefix = "hourly")) %>%
    req_perform() %>%
    resp_body_json()
  for (f in files) cat("In the bucket: hourly/", f$name, "\n", sep = "")
}

# 4. MAKE A SIGNED LINK ###################################

# A signed link lets one person fetch one file without a key, until it expires.
# Send the link, never the key.
if (STUB) {
  cat("STUB: would POST to /storage/v1/object/sign/", BUCKET, "/", NAME, "\n", sep = "")
  cat("      with expiresIn =", EXPIRES_IN, "and print the link it returns.\n")
} else {
  signed = storage_request(paste0("/object/sign/", BUCKET, "/", NAME)) %>%
    req_body_json(list(expiresIn = EXPIRES_IN)) %>%
    req_perform() %>%
    resp_body_json()
  # The answer is a path that starts at /object/sign; the full link adds the project address.
  cat("Signed link, good for", EXPIRES_IN / 60, "minutes:\n")
  cat(paste0(SUPABASE_URL, "/storage/v1", signed$signedURL), "\n")
}
