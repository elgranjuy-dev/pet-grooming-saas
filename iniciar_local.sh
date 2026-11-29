#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

# Detener solo la instancia previa en el puerto 8001 (sin tocar otros proyectos en el puerto 8000)
pkill -f "[u]vicorn backend.main:app.*--port 8001" 2>/dev/null || true

nohup backend/venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8001 > backend.log 2>&1 &
BACKEND_PID=$!

echo "Servidor unificado FastAPI + Frontend iniciado (PID: $BACKEND_PID) -> http://127.0.0.1:8001 (log: backend.log)"
