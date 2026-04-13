#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

# Install deps if needed
if ! python -c "import fastapi" 2>/dev/null; then
  echo "Installing dependencies..."
  pip install -r requirements.txt
fi

# Start FastAPI backend in background
echo "Starting backend at http://localhost:8000 ..."
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to be ready
sleep 2

# Start Streamlit frontend
echo "Starting frontend at http://localhost:8501 ..."
streamlit run frontend/app.py --server.port 8501 --server.headless true

# Cleanup on exit
kill "$BACKEND_PID" 2>/dev/null || true
