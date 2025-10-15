# Graph Visualization App

Interactive Streamlit web app for visualizing planar subgraph algorithms using ogdf-python.

## Features

- 🎲 **Generate random graphs** (Barabási-Albert, Random Regular, Random, Planar)
- 📂 **Load benchmark graphs** (North, Rome datasets)
- ⚡ **Run algorithms** (BM, BM+, C, C+, Ni)
- 📊 **Side-by-side comparison** of algorithm results
- 🎨 **Interactive visualization** with highlighted deleted edges
- 📈 **Performance metrics** (runtime, density, deleted edges count)

## Setup

### 1. Install ogdf-python

From the ogdf-python directory:

```bash
cd /home/arne/repos/ogdf/experiments/ogdf-python

# Install in development mode (links to local OGDF build)
pip install -e .
```

**Note**: ogdf-python requires a **shared library** build of OGDF. If you haven't built OGDF with shared libraries, run:

```bash
cd /home/arne/repos/ogdf
mkdir -p build-shared
cd build-shared
cmake .. -DBUILD_SHARED_LIBS=ON -DCMAKE_BUILD_TYPE=Release
make -j8
```

Then set the environment variable:
```bash
export OGDF_BUILD_DIR=/home/arne/repos/ogdf/build-shared
```

### 2. Install Visualization Dependencies

```bash
cd /home/arne/repos/ogdf/experiments/replication
source venv-replication/bin/activate
pip install -r requirements_viz.txt
```

## Usage

### Launch the App

```bash
cd /home/arne/repos/ogdf/experiments/replication
source venv-replication/bin/activate

# Set OGDF build directory if needed
export OGDF_BUILD_DIR=/home/arne/repos/ogdf/build-shared

# Launch Streamlit
streamlit run visualize_app.py
```

The app will open in your browser at `http://localhost:8501`

### Using the App

1. **Select Graph Source** (sidebar)
   - Generate Random: Create synthetic graphs
   - Load from Benchmark: Load North/Rome graphs

2. **Generate/Load Graph**
   - Configure parameters (n, m, degree, etc.)
   - Click "Generate Graph" or "Load Graph"

3. **Run Algorithms**
   - Select which algorithms to run (BM, BM+, C, C+, Ni)
   - Toggle "Show deleted edges" option
   - Click "Run Algorithms"

4. **View Results**
   - Summary statistics table
   - Original graph visualization
   - Side-by-side algorithm results
   - Green edges = kept, red dashed = deleted

## Algorithm Reference

| Algorithm | Description | Performance |
|-----------|-------------|-------------|
| **BM** | Boyer-Myrvold | Very fast, non-maximal |
| **BM+** | BM + maximal extension | Fast, maximal |
| **C** | Cactus (7/18 approx) | Very fast, non-maximal |
| **C+** | Cactus + maximal extension | Fast, maximal, best quality |
| **Ni** | Naive maximal | Slowest, maximal |

## Troubleshooting

### ogdf-python not found

Make sure you've installed ogdf-python:
```bash
cd /home/arne/repos/ogdf/experiments/ogdf-python
pip install -e .
```

### cppyy import errors

ogdf-python requires a **shared library** build of OGDF. Check:
```bash
ls $OGDF_BUILD_DIR/libOGDF.so  # Should exist
```

If not, rebuild OGDF with `-DBUILD_SHARED_LIBS=ON`.

### Layout errors (nx.planar_layout)

For very large or complex graphs, spring layout is used as fallback. This is normal.

### Streamlit module not found

Install visualization dependencies:
```bash
pip install -r requirements_viz.txt
```

## Architecture

```
visualize_app.py
├── Graph Loading
│   ├── Generate random graphs (via OGDF)
│   └── Load benchmark .gml files
├── Algorithm Execution
│   ├── Run planar subgraph algorithms (via ogdf-python)
│   └── Track deleted edges and runtime
├── Visualization
│   ├── Convert OGDF → NetworkX
│   ├── Compute graph layouts
│   └── Plot with matplotlib
└── Streamlit UI
    ├── Sidebar controls
    ├── Results display
    └── Interactive plots
```

## Performance Notes

- **Small graphs (n < 50)**: All algorithms run instantly, full interactivity
- **Medium graphs (50 ≤ n < 200)**: Algorithms fast, layout computation slower
- **Large graphs (n ≥ 200)**: May take several seconds, consider using spring layout

## Future Enhancements

- [ ] Save/export graph visualizations
- [ ] Animation of edge deletion process
- [ ] Diff view (compare two algorithms)
- [ ] More layout algorithms
- [ ] Graph statistics panel
- [ ] Batch processing mode

## References

- Chimani et al. (2016): "A Note on the Practicality of Maximal Planar Subgraph Algorithms"
- OGDF: https://ogdf.uos.de/
- ogdf-python: https://github.com/N-Coder/ogdf-python
- Streamlit: https://streamlit.io/
