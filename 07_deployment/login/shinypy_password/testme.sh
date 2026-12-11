#!/bin/bash
cd 07_deployment/positconnectcloud/shinypy_password
python -m shiny run app.py --host 0.0.0.0 --port 8000
