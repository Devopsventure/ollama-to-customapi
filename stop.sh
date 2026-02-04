#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f ".pid" ]; then
    PID=$(cat .pid)
    if kill -0 $PID 2>/dev/null; then
        echo "Stopping proxy (PID: $PID)..."
        kill $PID
        rm .pid
        echo "Stopped."
    else
        echo "Process not running. Cleaning up."
        rm .pid
    fi
else
    # Try to find and kill by port
    PID=$(lsof -t -i :4000 2>/dev/null)
    if [ -n "$PID" ]; then
        echo "Stopping proxy on port 4000 (PID: $PID)..."
        kill $PID
        echo "Stopped."
    else
        echo "Proxy not running."
    fi
fi
