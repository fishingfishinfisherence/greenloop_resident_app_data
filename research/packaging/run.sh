#!/bin/bash
# Green Loop — One-click startup for macOS/Linux
# Usage: chmod +x run.sh && ./run.sh

set -e
cd "$(dirname "$0")"

echo "=== Green Loop Dashboard ==="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found. Please install Python 3.9+."
    echo "  brew install python3"
    exit 1
fi

# Create venv if not exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt

echo ""
echo "Which version?"
echo "  1) English (default)"
echo "  2) Traditional Chinese (繁體中文)"
read -p "Enter 1 or 2: " choice

if [ "$choice" = "2" ]; then
    echo "Starting dashboard (繁體中文)..."
    streamlit run app_tc.py
else
    echo "Starting dashboard (English)..."
    streamlit run app.py
fi
