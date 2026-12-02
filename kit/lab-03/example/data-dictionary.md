# Data dictionary: bench.csv

One row per prompt per run per machine. Written by `bench.py` or `bench.R`; nobody types a row.

| column | unit | written by | meaning |
|---|---|---|---|
| machine | none (a label) | the person who runs the script | which machine answered, e.g. laptop-a or pi5-class |
| prompt_id | none (a label) | prompts.csv | which of the ten fixed prompts, P01 to P10 |
| run | count | the bench script | 1, 2 or 3; run 1 comes right after the model is emptied from memory |
| cold | TRUE or FALSE | the bench script | TRUE only on the first row, when the model had to load |
| first_word_s | seconds | the bench script, from Ollama's load and prompt times | wait before the first word appears |
| words_per_s | word-pieces a second | the bench script, from Ollama's eval count and time | writing speed once it has started |
| memory_gb | gigabytes | the bench script, from Ollama's list of loaded models | memory the loaded model takes |
