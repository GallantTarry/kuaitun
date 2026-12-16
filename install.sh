#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "${SCRIPT_DIR}/kuaitun.py"
sudo ln -sf "${SCRIPT_DIR}/kuaitun.py" /usr/local/bin/kuaitun

echo "[kuaitun] 已安装全局命令 -> /usr/local/bin/kuaitun"
echo "下一步可执行: sudo kuaitun serve --daemon"