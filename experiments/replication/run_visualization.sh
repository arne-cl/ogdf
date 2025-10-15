#!/bin/bash
# Convenience script to run the visualization app

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
OGDF_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
BUILD_DIR="$OGDF_ROOT/build-shared"

cd "$SCRIPT_DIR"

# Check if venv exists
if [ ! -d "venv-replication" ]; then
    echo "Error: Virtual environment not found"
    echo "Please run: python -m venv venv-replication"
    exit 1
fi

# Activate venv
source venv-replication/bin/activate

# Set OGDF build directory
export OGDF_BUILD_DIR="$BUILD_DIR"

# Launch streamlit
echo "Launching Streamlit visualization app..."
echo "Open your browser at: http://localhost:8501"
echo ""

streamlit run visualize_app.py
