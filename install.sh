#!/usr/bin/env bash
set -euo pipefail

# Register `kuaitun` and short alias `kt` globally on Linux without requiring pip.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "${SCRIPT_DIR}/kuaitun.py"
sudo ln -sf "${SCRIPT_DIR}/kuaitun.py" /usr/local/bin/kuaitun
sudo ln -sf "${SCRIPT_DIR}/kuaitun.py" /usr/local/bin/kt

echo "[kuaitun] Installed global commands: kuaitun, kt"
echo "[kuaitun] Next step: sudo kt serve --daemon"