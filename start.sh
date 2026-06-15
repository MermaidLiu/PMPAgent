#!/bin/bash
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== PMP-Agent 一键启动 ==="

# 1. 安装依赖
if [ ! -d ".venv" ]; then
  echo "[1/3] 创建虚拟环境..."
  python3 -m venv .venv
else
  echo "[1/3] 虚拟环境已存在，跳过创建"
fi

source .venv/bin/activate
echo "[1/3] 安装 Python 依赖..."
pip install -q -r backend/requirements.txt -r ml/requirements.txt

mkdir -p data/dicom models

# 2. 启动后端
echo "[2/3] 启动后端 http://localhost:8000"
cd backend
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
cd "$ROOT"

# 3. 启动前端
echo "[3/3] 启动前端 http://localhost:3000"
cd frontend
if [ ! -d "node_modules" ]; then
  npm install
fi
npm run dev &
FRONTEND_PID=$!
cd "$ROOT"

echo ""
echo "PMP-Agent 已启动"
echo "  前端:     http://localhost:3000"
echo "  后端:     http://localhost:8000"
echo "  API 文档: http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止所有服务"

cleanup() {
  echo ""
  echo "正在停止服务..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  exit 0
}
trap cleanup INT TERM EXIT

wait
