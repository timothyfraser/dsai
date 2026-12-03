#!/bin/bash

# dependencies.sh

# Installs all R and Python dependencies for this repository
# Run this script from the project root: source 00_quickstart/dependencies.sh

# --- SYSTEM DEPENDENCIES ---
# Python and R must be installed manually on Windows.
# Download Python: https://www.python.org/downloads/
# Download R: https://cran.r-project.org/bin/windows/base/
# (Recommended: Python 3.12, R 4.4.1)

# --- PYTHON DEPENDENCIES ---
# Find the Python that exists. Mac and Linux name it python3; Windows (Git Bash) names it python.
FAILED=""
if command -v python3 &> /dev/null; then
  PY=python3
elif command -v python &> /dev/null; then
  PY=python
else
  PY=""
  echo "⚠️ Python not found. Please install Python manually."
  FAILED="$FAILED python"
fi

if [ -n "$PY" ]; then
  "$PY" --version

  # --- PIP INSTALLATION (if missing) ---
  # Using "$PY" -m pip guarantees pip belongs to the same Python we just found.
  if ! "$PY" -m pip --version &> /dev/null; then
    echo "⚠️ pip not found. Attempting to install pip..."
    # Download get-pip.py
    curl -O https://bootstrap.pypa.io/get-pip.py
    # Try to use python to install pip
    "$PY" get-pip.py
    # Clean up
    rm -f get-pip.py
    # Re-check pip
    "$PY" -m pip --version || echo "❌ pip installation failed. Please install pip manually: https://pip.pypa.io/en/stable/installation/"
  else
    echo "✅ pip is already installed."
  fi

  # Install Python packages (python-dotenv reads your .env files)
  "$PY" -m pip install --upgrade pip || FAILED="$FAILED pip-upgrade"
  for pkg in fastapi uvicorn pydantic pandas requests matplotlib shiny python-dotenv; do
    "$PY" -m pip install "$pkg" || FAILED="$FAILED $pkg"
  done
fi

# --- R DEPENDENCIES ---
# Ensure R is available
R --version || { echo "⚠️ R not found. Please install R manually."; FAILED="$FAILED R"; }

# Install R packages (run in R)
R -q -e 'install.packages(c(
  "shiny", "plumber", "jsonlite", "httr", "httr2", "dplyr", "readr", "googlesheets4", "ollamar", "future", "parallel", "stringr", "ggplot2"
), repos = c(CRAN = "https://packagemanager.posit.co/cran/latest"))' || FAILED="$FAILED R-packages"

# --- DONE ---
if [ -z "$FAILED" ]; then
  echo "✅ All dependencies installation commands ran without errors."
else
  echo "❌ These steps failed:$FAILED. Scroll up for the error messages, fix them, and run this script again."
fi
