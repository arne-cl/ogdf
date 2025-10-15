#!/bin/bash
# Setup script for visualization app

set -e

echo "==================================================================="
echo "Setting up Visualization App for Planar Subgraph Algorithms"
echo "==================================================================="
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
OGDF_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "OGDF root: $OGDF_ROOT"
echo ""

# Step 1: Build OGDF with shared libraries
echo "Step 1: Building OGDF with shared libraries..."
echo "------------------------------------------------"

BUILD_DIR="$OGDF_ROOT/build-shared"

if [ -f "$BUILD_DIR/libOGDF.so" ]; then
    echo "✓ Shared library already exists at $BUILD_DIR/libOGDF.so"
else
    echo "Building OGDF with -DBUILD_SHARED_LIBS=ON..."
    mkdir -p "$BUILD_DIR"
    cd "$BUILD_DIR"
    cmake .. -DBUILD_SHARED_LIBS=ON -DCMAKE_BUILD_TYPE=Release
    make -j$(nproc)
    echo "✓ OGDF shared library built successfully"
fi

echo ""

# Step 2: Install ogdf-python
echo "Step 2: Installing ogdf-python..."
echo "------------------------------------------------"

cd "$SCRIPT_DIR"

# Activate venv
if [ ! -d "venv-replication" ]; then
    echo "✗ Virtual environment not found. Please run:"
    echo "  python -m venv venv-replication"
    echo "  source venv-replication/bin/activate"
    echo "  pip install -r requirements.txt"
    exit 1
fi

source venv-replication/bin/activate

# Set OGDF_BUILD_DIR for ogdf-python
export OGDF_BUILD_DIR="$BUILD_DIR"

# Install ogdf-python in development mode
OGDF_PYTHON_DIR="$OGDF_ROOT/experiments/ogdf-python"

if [ ! -d "$OGDF_PYTHON_DIR" ]; then
    echo "✗ ogdf-python directory not found at $OGDF_PYTHON_DIR"
    exit 1
fi

cd "$OGDF_PYTHON_DIR"
pip install -e .

echo "✓ ogdf-python installed successfully"
echo ""

# Step 3: Verify installation
echo "Step 3: Verifying installation..."
echo "------------------------------------------------"

python3 -c "from ogdf_python import ogdf; print('✓ ogdf-python import successful')"
python3 -c "import streamlit; print('✓ streamlit import successful')"
python3 -c "import networkx; print('✓ networkx import successful')"

echo ""
echo "==================================================================="
echo "✓ Setup complete!"
echo "==================================================================="
echo ""
echo "To launch the visualization app:"
echo "  cd $SCRIPT_DIR"
echo "  source venv-replication/bin/activate"
echo "  export OGDF_BUILD_DIR=$BUILD_DIR"
echo "  streamlit run visualize_app.py"
echo ""
echo "Or use the convenience script:"
echo "  ./run_visualization.sh"
echo ""
