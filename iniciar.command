#!/bin/zsh
# Dê dois cliques neste arquivo para abrir o transcritor.
export PATH="/opt/homebrew/bin:$PATH"
cd "$(dirname "$0")" && exec python3 app.py
