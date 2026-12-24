#!/bin/bash
set -e

cd /app/backend
uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-7860}" &
BACKEND_PID=$!

# Wait for FastAPI to bind before starting ingestor
sleep 4

cd /app/ingestor
python main.py &
INGESTOR_PID=$!

wait -n "$BACKEND_PID" "$INGESTOR_PID"
exit $?
