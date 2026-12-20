#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p output
git archive --format=zip --prefix=RetinaLab/ -o output/RetinaLab-macOS.zip HEAD -- \
    RetinaLab.command .streamlit/config.toml .python-version app.py pyproject.toml \
    uv.lock README.md LICENSE src configs docs data/README.md
