# Same path convention as 06_function_calling/mcp_plumber/runme.R (repository root = getwd()).
# Tim Fraser
# Execute this script from bash using: Rscript 93_autonomous_agents/agentr/runme.R
plumber::plumb("93_autonomous_agents/agentr/plumber.R")$run(host = "0.0.0.0", port = 8001L)
