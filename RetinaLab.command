#!/bin/zsh
# Resolve the project even if Finder launches a desktop symlink.
set -eu
cd "${0:A:h}"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.cargo/bin"
export PYTHONPATH="$PWD/src"
export PYTHONNOUSERSITE=1
print 'RetinaLab açılıyor…  /  Starting RetinaLab…'
print 'Durdurmak için bu pencerede Ctrl+C kullanın.  /  Press Ctrl+C here to stop.'
if command -v uv >/dev/null 2>&1; then
    uv sync --locked
elif [[ ! -x .venv/bin/python ]]; then
    print -u2 'uv bulunamadı. / Install uv: https://docs.astral.sh/uv/getting-started/installation/'
    exit 1
fi
exec .venv/bin/python -m streamlit run app.py --server.address=127.0.0.1 --server.headless=false --server.showEmailPrompt=false
