#!/bin/bash
set -e

echo "=== Ollama to Custom API Proxy Installer ==="
echo ""

# Check for Python
if command -v python3.12 &> /dev/null; then
    PYTHON=python3.12
elif command -v python3 &> /dev/null; then
    PYTHON=python3
    echo "Warning: Python 3.12 recommended (3.14 has uvloop issues)"
else
    echo "Error: Python 3 not found"
    echo "Install with: brew install python@3.12"
    exit 1
fi

echo "Using Python: $PYTHON"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON -m venv .venv
fi

# Activate and install dependencies
echo "Installing dependencies..."
source .venv/bin/activate
pip install -q -r requirements.txt

# Create config if not exists
if [ ! -f "config.yaml" ]; then
    cp config.example.yaml config.yaml
    echo ""
    echo "Created config.yaml - please edit with your API key and model"
fi

# Create logs directory
mkdir -p logs

# Make scripts executable
chmod +x start.sh stop.sh 2>/dev/null || true

echo ""
echo "=== Installation Complete ==="
echo ""
echo "Next steps:"
echo "1. Edit config.yaml with your API key and model"
echo "2. Run: ./start.sh"
echo "3. Connect: OLLAMA_HOST=http://localhost:4000 ollama launch claude"
echo ""
