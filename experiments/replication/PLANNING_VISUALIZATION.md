# Graph Visualization Planning

**Goal**: Visualize non-planar input graphs and their resulting planar subgraphs from all algorithms (BM, BM+, C, C+, Ni) for qualitative comparison.

## Overview

Create an interactive visualization tool that displays:
1. **Original non-planar graph** (with all edges)
2. **Algorithm results side-by-side** (BM, BM+, C, C+, Ni)
3. **Deleted edges highlighted** (shown in different color/style)
4. **Graph metrics** (nodes, edges, density, deleted edges count)

## Visualization Approach Options

### Option 1: Streamlit Web App (Recommended)

**Description**: Interactive web dashboard using Streamlit

**Features**:
- Graph selector dropdown
- Side-by-side comparison of all algorithms
- Interactive zoom/pan
- Toggle deleted edges on/off
- Display metrics and statistics
- Export functionality

**Tech Stack**:
- **Streamlit** for web interface
- **NetworkX** for graph data structures
- **Plotly** for interactive plots (or **pyvis** for network graphs)
- **GraphML** or **JSON** for graph export from C++

**Pros**:
✅ Interactive and user-friendly
✅ Easy to deploy and share
✅ No frontend coding needed
✅ Great for exploration and demos
✅ Built-in widgets (sliders, dropdowns, etc.)

**Cons**:
❌ Requires running server
❌ Layout computation can be slow for large graphs
❌ Less suitable for static publications

**Estimated effort**: ~300-400 lines Python

---

### Option 2: Jupyter Notebook with Interactive Widgets

**Description**: Jupyter notebook with ipywidgets for interactivity

**Features**:
- Interactive graph selector
- Inline visualization with matplotlib or plotly
- Can export to HTML
- Good for exploratory analysis

**Tech Stack**:
- Jupyter + ipywidgets
- NetworkX + matplotlib/plotly
- GraphML for data

**Pros**:
✅ Good for research/exploration
✅ Can export to static HTML
✅ Integrates with existing analysis pipeline
✅ Easy to document and share notebooks

**Cons**:
❌ Less polished than dedicated web app
❌ Requires Jupyter environment
❌ Limited interactivity compared to Streamlit

**Estimated effort**: ~200-300 lines Python

---

### Option 3: Static Plot Generation (matplotlib/seaborn)

**Description**: Generate static PNG/PDF files showing graph layouts

**Features**:
- One plot per graph showing all algorithm results
- Grid layout (2×3 or 3×2)
- Publication-ready quality
- Batch generation for all graphs

**Tech Stack**:
- NetworkX + matplotlib
- Graphviz for layouts (optional)
- PIL/Pillow for image composition

**Pros**:
✅ Publication-ready static images
✅ No server/runtime needed
✅ Easy to include in papers/reports
✅ Can generate all at once

**Cons**:
❌ No interactivity
❌ Fixed layouts may not be optimal
❌ Harder to explore many graphs

**Estimated effort**: ~200-250 lines Python

---

### Option 4: Graphviz DOT Visualization

**Description**: Export to DOT format and use Graphviz for rendering

**Features**:
- Professional graph layouts
- Support for planar layouts
- SVG/PDF output
- Command-line batch processing

**Tech Stack**:
- C++ exports DOT files
- Graphviz for rendering
- Optional: Python wrapper (pygraphviz)

**Pros**:
✅ High-quality layouts
✅ Native planar layout algorithms
✅ Publication-quality output
✅ Well-established tool

**Cons**:
❌ Less interactive
❌ Requires Graphviz installation
❌ Separate tool from Python pipeline

**Estimated effort**: ~150-200 lines (Python + scripts)

---

### Option 5: Web-based (D3.js/Cytoscape.js)

**Description**: Full web application with JavaScript visualization libraries

**Features**:
- Highly interactive
- Professional appearance
- Can deploy as static site
- Advanced layouts and animations

**Tech Stack**:
- HTML/CSS/JavaScript
- D3.js or Cytoscape.js
- Python backend (Flask) or static JSON export

**Pros**:
✅ Most interactive
✅ Professional appearance
✅ Can deploy as static site
✅ Full control over UX

**Cons**:
❌ Requires frontend development
❌ Significantly more effort
❌ Steeper learning curve

**Estimated effort**: ~600-1000 lines (Python + JS + HTML/CSS)

---

## Recommended Solution: Streamlit Web App

Based on requirements, **Option 1 (Streamlit)** is recommended because:
- ✅ Interactive and user-friendly
- ✅ Pure Python (no frontend coding)
- ✅ Quick to implement and iterate
- ✅ Great for demos and exploration
- ✅ Can export visualizations

---

## Technical Design: Streamlit Implementation

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit Web App                         │
├─────────────────────────────────────────────────────────────┤
│  1. Graph Selection (dropdown/list)                          │
│  2. Display Original Graph + Metrics                         │
│  3. Display Algorithm Results (grid: 2×3 or 1×5)            │
│  4. Controls (toggle deleted edges, layout algorithm)        │
│  5. Export (PNG, PDF, GraphML)                              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│              Graph Data Loading (Python)                     │
│  - Load GraphML/JSON exports from C++                       │
│  - Parse original graph + deleted edges per algorithm        │
│  - Build NetworkX graph objects                             │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│        C++ Export Module (new addition to Phase 1-3)         │
│  - Export graph to GraphML or JSON                          │
│  - Include node positions (if using OGDF layout)            │
│  - Mark deleted edges per algorithm                         │
└─────────────────────────────────────────────────────────────┘
```

### Data Format Options

#### Option A: GraphML (XML-based)

**Pros**: Standard format, supports attributes, readable
**Cons**: Verbose, slower to parse

```xml
<graphml>
  <graph id="G">
    <node id="0"/>
    <node id="1"/>
    <edge source="0" target="1"/>
  </graph>
</graphml>
```

OGDF can export GraphML: `GraphIO::writeGraphML()`

#### Option B: JSON (Custom Format)

**Pros**: Fast, lightweight, easy to parse in Python
**Cons**: Custom format requires documentation

```json
{
  "name": "graph01.gml",
  "n": 10,
  "m": 20,
  "nodes": [0, 1, 2, ...],
  "edges": [[0,1], [1,2], ...],
  "positions": {"0": [x, y], ...},
  "algorithms": {
    "BM": {"deleted_edges": [[0,5], [2,3]], "runtime": 0.001},
    "BM+": {"deleted_edges": [[0,5]], "runtime": 0.01},
    ...
  }
}
```

**Recommended**: JSON for simplicity and speed

#### Option C: Multiple Files

One file per graph+algorithm combination:
```
graph_data/
  graph01_original.json
  graph01_BM.json
  graph01_BM+.json
  ...
```

**Pros**: Simple, modular
**Cons**: Many files, harder to manage

---

## Implementation Plan

### Phase 5a: C++ Graph Export

**Goal**: Modify C++ experiments to export graph data

**Tasks**:
1. Add JSON export function to C++
   - Export original graph structure (nodes, edges)
   - Optional: Export OGDF layout positions
   - Export deleted edges per algorithm
2. Integrate into Phase 1/3 experiments
   - After running algorithms, export data
   - Save to `graph_data/` directory
3. Handle coordinate computation
   - Option 1: Use OGDF layout algorithms (FMMMLayout, SugiyamaLayout)
   - Option 2: Compute layouts in Python (simpler, more flexible)

**Implementation**:
```cpp
// Add to main.cpp / main-phase3.cpp
void exportGraphToJSON(const Graph& G, const std::string& graphName,
                       const std::map<string, List<edge>>& deletedEdgesPerAlgo,
                       const string& outputPath);
```

**Estimated effort**: ~100-150 lines C++

---

### Phase 5b: Streamlit Visualization App

**Goal**: Create interactive web app for graph visualization

**Tasks**:
1. **Setup** (~50 lines)
   - Streamlit app structure
   - Load graph data from JSON files
   - Build NetworkX graph objects

2. **Graph Selection** (~50 lines)
   - Sidebar with graph selector
   - Filter by graph type, size, etc.
   - Display graph metadata

3. **Visualization Functions** (~150 lines)
   - Function to plot NetworkX graph with plotly/matplotlib
   - Highlight deleted edges in different color
   - Layout computation (spring, kamada-kawai, planar)
   - Color scheme for nodes/edges

4. **Main Display** (~100 lines)
   - Original graph visualization
   - Grid of algorithm results (2×3 or 1×5)
   - Metrics display (n, m, density, deleted edges)

5. **Interactive Controls** (~50 lines)
   - Toggle deleted edges visibility
   - Layout algorithm selector
   - Zoom/pan controls (via plotly)
   - Export buttons

**File structure**:
```
experiments/replication/
  visualize_app.py           # Main Streamlit app
  graph_loader.py            # Load and parse JSON data
  graph_plotter.py           # Plotting functions
  graph_data/                # Exported graph data
    *.json
  requirements_viz.txt       # Additional dependencies
```

**Dependencies** (add to requirements):
```txt
streamlit>=1.28.0
networkx>=3.0
plotly>=5.17.0
# OR: pyvis>=0.3.2  (alternative to plotly)
```

**Estimated effort**: ~400 lines Python

---

### Phase 5c: Layout and Styling

**Layout Algorithms** (NetworkX):
- `spring_layout` - Force-directed (good for small graphs)
- `kamada_kawai_layout` - Good for general graphs
- `planar_layout` - For planar graphs (if nx.is_planar)
- `spectral_layout` - Uses graph Laplacian

**For planar graphs**: Can use `nx.planar_layout()` for nice visualization

**Styling**:
- Original graph: Black edges
- Deleted edges: Red dashed lines
- Kept edges: Green solid lines
- Nodes: Colored by degree or community

**Estimated effort**: Included in Phase 5b

---

## Alternative: Quick Static Plots

If Streamlit is too complex, create a simpler batch plotting script:

**File**: `visualize_static.py`

```python
def plot_graph_comparison(graph_data):
    """Generate 2×3 grid showing original + 5 algorithm results."""
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))

    # Plot original
    plot_graph(graph_data['original'], axes[0, 0], "Original")

    # Plot each algorithm
    for idx, algo in enumerate(['BM', 'BM+', 'C', 'C+', 'Ni']):
        row, col = divmod(idx + 1, 3)
        plot_graph(graph_data[algo], axes[row, col], algo)

    plt.tight_layout()
    plt.savefig(f"plots/{graph_name}_comparison.png")
```

**Usage**:
```bash
python visualize_static.py  # Generate all comparison plots
```

**Estimated effort**: ~200 lines Python

---

## Directory Structure (Final)

```
experiments/replication/
  # Existing files
  main.cpp
  main-phase3.cpp
  analyze.py
  requirements.txt
  venv-replication/

  # New visualization files
  visualize_app.py           # Streamlit app (Phase 5b)
  graph_loader.py            # Data loading utilities
  graph_plotter.py           # Plotting functions
  requirements_viz.txt       # Additional viz dependencies

  # Exported graph data
  graph_data/
    north_graph01.json
    rome_graph01.json
    baal_n100_d2_i0.json
    regular_n100_d2_i0.json
    ...

  # Generated visualizations
  visualizations/
    *.png                    # Static plots (if using static approach)
```

---

## Usage (Streamlit App)

```bash
# Setup (one time)
cd experiments/replication
source venv-replication/bin/activate
pip install -r requirements_viz.txt

# Run experiments with graph export
./replication-phase1 --export-graphs  # (modified version)
./replication-phase3 --export-graphs

# Launch visualization app
streamlit run visualize_app.py

# Opens browser at http://localhost:8501
```

---

## Features Breakdown (Streamlit App)

### Must-Have Features
1. ✅ Load and display multiple graphs
2. ✅ Show original graph + all algorithm results
3. ✅ Highlight deleted edges
4. ✅ Display metrics (n, m, density, runtime)
5. ✅ Graph selector dropdown

### Nice-to-Have Features
6. ⭐ Interactive zoom/pan (via plotly)
7. ⭐ Toggle deleted edges on/off
8. ⭐ Layout algorithm selector
9. ⭐ Filter by graph size/type
10. ⭐ Export current view to PNG

### Advanced Features (Optional)
11. 💡 Diff view (compare two algorithms)
12. 💡 Animation of edge deletion
13. 💡 Node selection and inspection
14. 💡 Statistics panel with histograms
15. 💡 Search for specific graphs

---

## Layout Considerations

### Small Graphs (n < 50)
- Use force-directed layouts (spring, Kamada-Kawai)
- Can show node labels
- Interactive exploration works well

### Medium Graphs (50 ≤ n < 500)
- Use spectral or Kamada-Kawai layout
- Hide node labels (too cluttered)
- Focus on edge structure

### Large Graphs (n ≥ 500)
- Use faster layouts (spectral, random)
- Simplify edge rendering
- Consider showing subgraphs only
- May need to subsample for visualization

---

## Visualization Libraries Comparison

| Library | Interactive | Quality | Speed | Ease of Use |
|---------|-------------|---------|-------|-------------|
| **Plotly** | ✅ Excellent | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| **pyvis** | ✅ Excellent | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **matplotlib** | ❌ Static | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ |
| **Graphviz** | ❌ Static | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **D3.js** | ✅ Excellent | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ |

**Recommendation**: Start with **pyvis** (easiest) or **plotly** (most control)

---

## Timeline Estimate

### Streamlit Approach (Recommended)
- Phase 5a (C++ export): 2-3 hours
- Phase 5b (Streamlit app): 4-6 hours
- Testing and refinement: 2-3 hours
- **Total**: 8-12 hours

### Static Plots Approach
- Phase 5a (C++ export): 2-3 hours
- Static plotting script: 2-3 hours
- Testing and refinement: 1-2 hours
- **Total**: 5-8 hours

---

## Success Criteria

**Minimum Viable Visualization**:
1. ✅ Display at least 5 graphs from experiments
2. ✅ Show original + all 5 algorithm results
3. ✅ Deleted edges clearly marked
4. ✅ Basic metrics displayed
5. ✅ Easy to navigate between graphs

**Stretch Goals**:
6. Interactive zoom/pan
7. Multiple layout algorithms
8. Export functionality
9. Filtering and search
10. Comparison mode

---

## Risk Mitigation

**Risk**: Layouts look bad for some graphs
- **Mitigation**: Offer multiple layout algorithms, let user choose

**Risk**: Large graphs are too slow to render
- **Mitigation**: Add graph size filter, subsample large graphs

**Risk**: Too many graphs to navigate
- **Mitigation**: Add filtering, search, pagination

**Risk**: C++ export is complex
- **Mitigation**: Start with simple JSON format, enhance later

---

## Next Steps

1. Review plan with user and confirm Streamlit approach
2. Implement Phase 5a: C++ graph export
3. Test export with a few graphs
4. Implement Phase 5b: Basic Streamlit app
5. Iterate on styling and features
6. Test with full dataset
7. Document usage and deploy (optional)

---

## References

- **Streamlit**: https://streamlit.io/
- **NetworkX**: https://networkx.org/
- **Plotly**: https://plotly.com/python/network-graphs/
- **pyvis**: https://pyvis.readthedocs.io/
- **OGDF GraphML**: https://ogdf.github.io/doc/ogdf/group__graph-io.html
