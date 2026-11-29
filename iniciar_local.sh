#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Detener solo instancias previas de este proyecto (incluso si quedó alguna en 8000) sin afectar otros proyectos
pkill -f "$SCRIPT_DIR/backend/venv/bin/.*uvicorn" 2>/dev/null || true
pkill -f "[u]vicorn backend.main:app.*--port 8001" 2>/dev/null || true

nohup "$SCRIPT_DIR/backend/venv/bin/uvicorn" backend.main:app --host 0.0.0.0 --port 8001 > backend.log 2>&1 &
BACKEND_PID=$!

echo "Servidor unificado furgo.mx iniciado (PID: $BACKEND_PID) -> http://127.0.0.1:8001 (log: backend.log)"
