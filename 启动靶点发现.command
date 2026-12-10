#!/bin/bash
# Finder double-click entry point. Paths remain valid when the project is moved.
set -e
cd "$(dirname "$0")"
trap 'echo; echo "启动失败，请查看上方错误。按回车关闭窗口。"; read -r' ERR

echo "正在启动 Target Discovery Agent…"
if [ ! -x .venv/bin/python ]; then
    echo "首次运行：创建 Python 环境…"
    python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import streamlit; import target_agent' >/dev/null 2>&1; then
    echo "首次运行：安装界面依赖，可能需要几分钟…"
    .venv/bin/python -m pip install -e '.[ui]'
fi
exec .venv/bin/python launch.py
