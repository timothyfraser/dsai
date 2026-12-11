# README `93_autonomous_agents/agentr`

> **R / Plumber** edition of the disaster situational brief agent: same HTTP JSON contract as [`agentpy/`](../agentpy/README.md) (**`GET /health`**, **`POST /hooks/control`**, **`POST /hooks/agent`**). Uses **httr2** for an OpenAI-compatible **`/chat/completions`** call (Gemini free tier by default), **reticulate** + **CrewAI** **`SerperDevTool`** for **`web_search`**, and plain R for **`read_skill`** and guardrails.

---

## Quick start (local)

1. Install R packages: `plumber`, `jsonlite`, `httr2`, `reticulate`, `rsconnect` (optional, for deploy).
2. Create a Python environment with **`requirements.txt`** (same stack as agentpy for `crewai_tools`), then either:
   - `reticulate::install_python()` / `reticulate::py_install(c("crewai[tools]"), pip = TRUE)`, or  
   - Point **`RETICULATE_PYTHON`** in `.env` at that interpreter.
3. Copy **`.env.example`** → **`.env`** in **`agentr/`** (or repo root) and set at least **`GEMINI_API_KEY`**. Optional: **`LLM_MODEL`** (default `gemini-flash-lite-latest`) and **`LLM_BASE_URL`**. For a local model, set **`LLM_BASE_URL=http://localhost:11434/v1`** and **`LLM_MODEL=granite4:3b`**; no key is needed. The free tier may use your prompts to improve Google's products, so send only public or made-up data.
4. From the **repository root** (same path convention as [`mcp_plumber/runme.R`](../../06_function_calling/mcp_plumber/runme.R)):

```r
source("93_autonomous_agents/agentr/runme.R")
```

or:

```r
Rscript 93_autonomous_agents/agentr/runme.R
```

5. **`GET http://127.0.0.1:8000/health`** and **`POST http://127.0.0.1:8000/hooks/agent`** with JSON `{"task":"…"}` (same as agentpy).

Optional: **`logs/agent.log`** when **`AGENT_LOG_FILE`** is unset (see agentpy README for disable flags).

---

## Activities

Module activities live in **[`93_autonomous_agents/`](../)** and cover **either** R (**this folder**) or Python (**[`agentpy/`](../agentpy/README.md)**). Complete in order:

1. [ACTIVITY: Run the Autonomous Agent Locally](../ACTIVITY_agent_local.md) — **R track:** follow Quick start above; **Python track:** see **[`agentpy/README.md`](../agentpy/README.md)**.
2. [ACTIVITY: Deploy the Autonomous Agent](../ACTIVITY_agent_deploy.md) — **R track:** **`manifestme.R`**, **`deployme.R`**, **`testme.R`** from repo root (see [Posit Connect](#posit-connect)); **Python track:** **`agentpy/manifestme.sh`**, **`deployme.sh`**, **`testme.py`**.

---

## Layout

| Path | Role |
|------|------|
| **`plumber.R`** | Plumber app: routes + session store + sources **`R/`** |
| **`R/guardrails.R`** | Turn caps, skill paths; **`agent_root()`** uses **`AGENTR_ROOT`** or auto-detect (cwd **`agentr/`** or repo-relative **`93_autonomous_agents/agentr`**) |
| **`R/context.R`** | **`AGENT.md`** + skill listing in system prompt |
| **`R/tools_reticulate.R`** | **`llm_tool_definitions`**, **`run_web_search`** (Serper via reticulate), **`run_read_skill`** |
| **`R/ollama_chat.R`** | One **`httr2`** round-trip to the chat endpoint |
| **`R/loop.R`** | **`run_research_loop`** (parity with agentpy **`loop.py`**) |
| **`R/logging.R`** | Optional file log |
| **`AGENT.md`**, **`skills/`** | Same instructional content as agentpy |
| **`requirements.txt`** | Python deps for reticulate on Connect |

---

## Posit Connect

- Deploy as an **R API** (Plumber), not the Python **`rsconnect deploy api`** flow.
- From the **repository root**: **`Rscript 93_autonomous_agents/agentr/manifestme.R`** (optional) then **`Rscript 93_autonomous_agents/agentr/deployme.R`**, following the same layout as [`mcp_plumber/deployme.R`](../../06_function_calling/mcp_plumber/deployme.R) (numbered sections, **`readRenviron(".env")`**, **`rsconnect::addServer`**, **`deployAPI`**). Use **`.env`** at the repo root with **`CONNECT_SERVER`**, **`CONNECT_API_KEY`**, and optional **`CONNECT_TITLE`**; the **`server`** name in **`deployme.R`** is **`connect-fraser`** — change it to match your **`addServer`** nickname if needed.
- Ensure Connect installs **`requirements.txt`** so **`reticulate`** can import **`crewai_tools`**.
- Set server env vars: **`GEMINI_API_KEY`**, optional **`LLM_MODEL`**, optional **`SERPER_API_KEY`**.

Smoke test after deploy: set **`AGENT_PUBLIC_URL`** in **`.env`** and run **`Rscript 93_autonomous_agents/agentr/testme.R`** from the repo root.

---

## Parity with agentpy

Same paths and JSON fields as FastAPI **`app.api`**: session **`session_id`** / **`resume_token`**, **`turn_cap`**, **`prefetch_search_used`**, **`forced_tool_round`**, **`min_completion_turns`**, HTTP **503** when stopped, **403** / **404** for bad resume, **500** on model errors.

**Note:** Plumber’s default JSON serializer may represent R **`NULL`** scalar fields (e.g. **`session_id`** on some error responses) as **`{}`** instead of JSON **`null`**. Treat **`{}`** as “no session id” when parsing; successful runs still return a string **`session_id`** as in Python.

---

← See [`../../16_data_management/README.md`](../../16_data_management/README.md) for the Module 10 activity index.
