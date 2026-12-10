# manifestme.R
# Write manifest.json for Posit Connect deployment of this Plumber API.
# Tim Fraser
# Rscript 13_pipelines/03_plumber/manifestme.R


rsconnect::writeManifest(
  appDir = "13_pipelines",
  appMode = "api",
  appPrimaryDoc = "03_plumber/plumber.R",
  forceGeneratePythonEnvironment = TRUE
)
