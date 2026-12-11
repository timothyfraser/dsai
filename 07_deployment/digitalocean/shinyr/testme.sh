#!/bin/bash
cd 07_deployment/digitalocean/shinyr
Rscript -e "shiny::runApp('app.R', host='0.0.0.0', port=3838)"
