#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PORT=${PORT:-4000}
DAEMON=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --daemon|-d)
            DAEMON=true
            shift
            ;;
        --port|-p)
            PORT="$2"
            shift 2
            ;;
        *)
            shift
            ;;
    esac
done

# Check if already running
if lsof -i :$PORT &> /dev/null; then
    echo "Error: Port $PORT is already in use"
    echo "Run: ./stop.sh or use a different port: PORT=4001 ./start.sh"
    exit 1
fi

# Activate virtual environment
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Run ./install.sh first."
    exit 1
fi

source .venv/bin/activate

# Check config
if [ ! -f "config.yaml" ]; then
    echo "config.yaml not found. Copy from config.example.yaml and edit."
    exit 1
fi

echo "Starting proxy on port $PORT..."

if [ "$DAEMON" = true ]; then
    mkdir -p logs
    nohup python proxy.py > logs/proxy.log 2>&1 &
    PID=$!
    echo $PID > .pid
    sleep 2

    if kill -0 $PID 2>/dev/null; then
        echo "Proxy started in background (PID: $PID)"
        echo "Logs: tail -f logs/proxy.log"
        echo ""
        echo "Connect with:"
        echo "  OLLAMA_HOST=http://localhost:$PORT ollama launch claude"
    else
        echo "Failed to start. Check logs/proxy.log"
        exit 1
    fi
else
    export PORT=$PORT
    python proxy.py
fi
