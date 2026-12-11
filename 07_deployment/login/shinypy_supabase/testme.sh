#!/bin/bash
cd 07_deployment/login/shinypy_supabase
python -m shiny run app.py --host 0.0.0.0 --port 8000
