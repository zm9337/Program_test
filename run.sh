#!/usr/bin/env bash
# 开发题 3 一键启动脚本（macOS / Linux / Git Bash）
# 用法：bash run.sh
set -e

cd "$(dirname "$0")"

# 1. 创建虚拟环境（首次运行）
if [ ! -d ".venv" ]; then
  echo "[1/3] 创建虚拟环境 .venv ..."
  python3 -m venv .venv
fi

# 2. 安装依赖
PYTHON=".venv/bin/python"
if [ -f ".venv/Scripts/python.exe" ]; then
  PYTHON=".venv/Scripts/python.exe"   # Windows Git Bash
fi
echo "[2/3] 安装依赖 ..."
"$PYTHON" -m pip install --quiet --upgrade pip
"$PYTHON" -m pip install --quiet -r requirements.txt

# 3. 启动服务（前端页面由后端静态托管，访问 http://127.0.0.1:8001/ 即可）
echo "[3/3] 启动服务：http://127.0.0.1:8001/  （账号 admin / 密码 admin123）"
"$PYTHON" -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
