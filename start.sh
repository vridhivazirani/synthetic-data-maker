#!/usr/bin/env bash
set -e

echo "🚀 Starting SYNTHIQ Universal Synthetic Data Intelligence Platform..."

# Activate Python Virtual Environment
source .venv/bin/activate

# Seed database if not initialized
python3 -m backend.app.database.seed

# Start FastAPI backend on port 8000
echo "⚡ Starting FastAPI backend service on http://localhost:8000..."
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Start Next.js frontend on port 3000
echo "💻 Starting Next.js frontend studio on http://localhost:3000..."
cd frontend
npm start &
FRONTEND_PID=$!

trap "echo 'Stopping SYNTHIQ...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM EXIT

echo "✨ SYNTHIQ is live!"
echo "👉 Frontend Studio: http://localhost:3000"
echo "👉 Backend API Docs: http://localhost:8000/docs"

wait
