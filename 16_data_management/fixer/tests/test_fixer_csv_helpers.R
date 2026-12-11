#' @name test_fixer_csv_helpers.R
#' @title Offline tests for fixer chunking + set_cell semantics + parse_function_arguments
#' @description No LLM, no network, no API key. R twin of test_fixer_csv_helpers.py.
#' Run from the repo root: Rscript 16_data_management/fixer/tests/test_fixer_csv_helpers.R

# 0. SETUP ###################################

library(dplyr)
library(readr)
library(stringr)

REPO = stringr::str_extract(getwd(), ".*dsai")
fixer_root = paste0(REPO, "/16_data_management/fixer")
source(file.path(fixer_root, "functions.R"), local = FALSE)

n_passed = 0L

# check(): print one line per passing case, stop with a clear message otherwise
check = function(label, ok) {
  if (!isTRUE(ok)) {
    stop("FAILED: ", label, call. = FALSE)
  }
  n_passed <<- n_passed + 1L
  cat("   OK  ", label, "\n", sep = "")
}

# Same patch rule as the batched fixer: only change the cell if expected_old_value matches.
apply_set_cell = function(df, args) {
  rid = as.integer(args$row_id)
  col = as.character(args$column_name %||% "")
  nv = as.character(args$new_value %||% "")
  ev = args$expected_old_value
  i = which(suppressWarnings(as.numeric(df$row_id)) == rid)[1]
  old = df[[col]][i]
  old = if (is.na(old)) "" else as.character(old)
  if (!is.null(ev)) {
    evs = if (is.na(ev)) "" else as.character(ev)
    if (old != evs) {
      return(df)
    }
  }
  df[[col]][i] = nv
  df
}

# 1. split_df_into_row_chunks ###################################

cat("test_fixer_csv_helpers: split_df_into_row_chunks ...\n")
# 11 rows, with row_id
iris2 = data.frame(row_id = 1:11, x = 0:10)
sizes = function(ch) vapply(ch, nrow, integer(1))

ch = split_df_into_row_chunks(iris2, 4)
check("11 rows, chunk size 4 -> 4/4/3", identical(sizes(ch), c(4L, 4L, 3L)))
ch10 = split_df_into_row_chunks(iris2, 10)
check("11 rows, chunk size 10 -> 10/1", identical(sizes(ch10), c(10L, 1L)))
ch1 = split_df_into_row_chunks(iris2, 1)
check("11 rows, chunk size 1 -> 11 chunks", length(ch1) == 11L)
check("0 rows -> 0 chunks", length(split_df_into_row_chunks(iris2[0, ], 5)) == 0L)
d30 = data.frame(row_id = as.character(1:30), sku = "X")
ch30 = split_df_into_row_chunks(d30, 10)
check("30 rows, chunk size 10 -> 10/10/10", identical(sizes(ch30), c(10L, 10L, 10L)))

# 2. apply_set_cell ###################################

cat("test_fixer_csv_helpers: apply_set_cell ...\n")
df = data.frame(row_id = c("1", "2", "3"), qty = c("0", "5", "1 1"))
df = apply_set_cell(df, list(row_id = 1, column_name = "qty", new_value = "", expected_old_value = "0"))
check("matching expected_old_value clears row 1", df$qty[df$row_id == "1"] == "")
df = apply_set_cell(df, list(row_id = 3, column_name = "qty", new_value = "11", expected_old_value = "1 1"))
check("matching expected_old_value sets row 3 to 11", df$qty[df$row_id == "3"] == "11")
df2 = apply_set_cell(df, list(row_id = 2, column_name = "qty", new_value = "9", expected_old_value = "wrong"))
check("wrong expected_old_value leaves row 2 unchanged", df2$qty[df2$row_id == "2"] == "5")

# 3. parse_function_arguments ###################################

cat("test_fixer_csv_helpers: parse_function_arguments ...\n")
check("NULL -> empty list", is.list(parse_function_arguments(NULL)) && length(parse_function_arguments(NULL)) == 0L)
check("'{}' -> empty list", is.list(parse_function_arguments("{}")) && length(parse_function_arguments("{}")) == 0L)
j = '{"row_id":2,"column_name":"qty","new_value":"7"}'
p = parse_function_arguments(j)
check("JSON string parses to row_id, column_name, new_value",
      p$row_id == 2 && p$column_name == "qty" && p$new_value == "7")

# 4. Parcels WKT parses ###################################

cat("test_fixer_csv_helpers: parcels WKT parses as sf object ...\n")
parcels_path = file.path(fixer_root, "data", "parcels_zoning_raw.csv")
if (file.exists(parcels_path) && requireNamespace("sf", quietly = TRUE)) {
  d = readr::read_csv(parcels_path, show_col_types = FALSE)
  x = sf::st_as_sf(d, wkt = "wkt", crs = 4326)
  check("parcels_zoning_raw.csv: >= 1 row, all geometries valid",
        nrow(x) >= 1L && all(sf::st_is_valid(x)))
} else {
  cat("   (skip: no parcels_zoning_raw.csv or sf not installed)\n")
}

cat("All ", n_passed, " offline checks passed.\n", sep = "")
