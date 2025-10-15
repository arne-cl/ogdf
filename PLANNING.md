# Replication Study Planning: Chimani et al. (2016) Maximal Planar Subgraph

This document outlines the plan to replicate the experimental study from:
**"A Note on the Practicality of Maximal Planar Subgraph Algorithms"** by Markus Chimani, Karsten Klein, and Tilo Wiedera (arXiv:1608.07505v1).

## Goal

Replicate the experimental comparison of maximal planar subgraph algorithms with minimal new code, leveraging existing OGDF implementations.

## Overview of Algorithms in Paper

All algorithms mentioned in the paper are already implemented in OGDF:

| Paper Name | OGDF Implementation | Header File |
|------------|---------------------|-------------|
| **Nï** (Naive) | `MaximalPlanarSubgraphSimple<int>()` | `MaximalPlanarSubgraphSimple.h` |
| **BM** (Boyer-Myrvold) | `PlanarSubgraphBoyerMyrvold` | `PlanarSubgraphBoyerMyrvold.h` |
| **BM+** (BM + Naive post) | `MaximalPlanarSubgraphSimple<int>(bm)` | Combine BM with wrapper |
| **C** (Cactus) | `PlanarSubgraphCactus<int>` | `PlanarSubgraphCactus.h` |
| **C+** (Cactus + Naive post) | `MaximalPlanarSubgraphSimple<int>(cactus)` | Combine Cactus with wrapper |
| **ILP** (Exact ILP) | `MaximumPlanarSubgraph<int>` | `MaximumPlanarSubgraph.h` |

Note: All classes are templated on cost type (use `int` or `double`). The cactus algorithm provides 7/18 approximation, BM is fast but non-maximal, and ILP is exact but slow.

## Dataset Availability

### Available in OGDF
- **North**: `/home/arne/repos/ogdf/test/resources/north/` (3 graphs currently visible)
- **Rome**: `/home/arne/repos/ogdf/test/resources/rome/` (2 graphs currently visible)

### Artificial Datasets to Generate
- **BaAl** (Barabási-Albert scale-free graphs): Use `preferentialAttachmentGraph()` from `graph_generators/randomized.h`
- **Regular** (random regular expander graphs): Use `randomRegularGraph()` from `graph_generators/randomized.h`

### Not Available (Skip for Initial Study)
- **SteinLib**: Not included in OGDF test resources. Can be obtained separately if needed, but not prioritized.

## Experimental Design

### Key Metrics (from Paper)

1. **Solution Quality**: Density = edges/vertices of the computed planar subgraph
2. **Runtime**: Wall-clock time in seconds
3. **Implementation Complexity**: Qualitative (already implemented, so just note API complexity)

### Instance Sets

Based on paper specifications:

#### 1. North Benchmark
- Use all non-planar graphs from `test/resources/north/`
- Group by |V| rounded to nearest multiple of 10

#### 2. Rome Benchmark
- Use all non-planar graphs from `test/resources/rome/` with ≥ 25 vertices
- Group by |V| rounded to nearest multiple of 10

#### 3. BaAl (Barabási-Albert Scale-Free)
Generate 20 instances for each combination:
- |V| ∈ {100, 1000, 10000}
- |E|/|V| ∈ {2, 3, 5, 10, 20}
- Total: 3 × 5 × 20 = 300 graphs

Parameters for generation:
```cpp
// For |E|/|V| = k, need total edges = k*n
// Start with small complete graph, add (n - minDeg) nodes
// Each new node connects to minDeg existing nodes
// So: total edges ≈ minDeg * (n - minDeg)
// Solve for minDeg given target density
```

#### 4. Regular (Random Regular Expander Graphs)
Generate 20 instances for each combination:
- |V| ∈ {100, 1000, 10000}
- |E|/|V| ∈ {2, 3, 5, 10, 20}
- Total: 3 × 5 × 20 = 300 graphs

Parameters for generation:
```cpp
// For |E|/|V| = k in undirected graph
// Each edge contributes 2 to sum of degrees
// So: sum of degrees = 2*|E| = 2*k*|V|
// For regular graph: degree d = 2*k
randomRegularGraph(G, n, 2*k);
```

Note: `randomRegularGraph()` requires n*d to be even. Adjust n if needed.

### Algorithms to Test

| Algorithm | Class Name | Notes |
|-----------|------------|-------|
| BM | `PlanarSubgraphBoyerMyrvold` | Fast, non-maximal |
| BM+ | `MaximalPlanarSubgraphSimple<int>(bm)` | Maximal extension of BM |
| C | `PlanarSubgraphCactus<int>` | 7/18 approximation |
| C+ | `MaximalPlanarSubgraphSimple<int>(cactus)` | Maximal extension of Cactus |
| Nï | `MaximalPlanarSubgraphSimple<int>()` | Pure naive with random edge order |
| ILP | `MaximumPlanarSubgraph<int>` | Exact, use 10min timeout |

For Nï with multi-start: The `MaximalPlanarSubgraphSimple` with floating-point cost type supports randomness and multiple runs. We can use this variant.

### Experimental Protocol

For each graph instance:

1. **Filter**: Skip if graph is already planar (all algorithms return immediately)
2. **Make simple and connected**: Use `makeSimpleUndirected()` and `makeConnected()`
3. **For each algorithm**:
   - Start timer
   - Call algorithm with unweighted edges (or unit weights)
   - Stop timer
   - Record: runtime, number of deleted edges, resulting density
   - For ILP: use 10-minute timeout
4. **Verify results**:
   - Resulting graph must be planar
   - For maximal algorithms (BM+, C+, Nï): verify each deleted edge would violate planarity

### Output Format

For each benchmark set, produce:
- CSV file with columns: `graph_name, n, m, algorithm, runtime_sec, deleted_edges, subgraph_density, status`
- Summary statistics grouped by |V| ranges (as in paper)
- Plots: density and runtime vs. |V| (grouped)

## Implementation Plan

### Phase 1: Basic Test Harness (Simple Version)
**Goal**: Run a single algorithm on North/Rome datasets

**Tasks**:
1. Create `experiments/replication/main.cpp` (or similar location)
2. Load graphs from `test/resources/north/` and `test/resources/rome/`
3. Filter out planar graphs
4. Run one algorithm (e.g., C+) on each graph
5. Measure time using `std::chrono`
6. Output basic statistics (console or CSV)

**Estimated effort**: ~100-150 lines of code

### Phase 2: Full Algorithm Comparison
**Goal**: Compare all 6 algorithms on existing benchmarks

**Tasks**:
1. Extend Phase 1 to support all algorithms
2. Add command-line options to select algorithms
3. Implement proper timing and verification
4. Generate CSV output with all metrics
5. Add timeout handling for ILP (10 minutes)

**Estimated effort**: Additional ~100 lines

### Phase 3: Artificial Graph Generation
**Goal**: Generate BaAl and Regular benchmark sets

**Tasks**:
1. Implement BaAl graph generation using `preferentialAttachmentGraph()`
   - For each (n, density) combination, generate 20 instances
   - Adjust parameters to achieve target density
   - Filter out planar instances or graphs that are too simple
2. Implement Regular graph generation using `randomRegularGraph()`
   - For each (n, density) combination, generate 20 instances
   - Handle even degree requirement
3. Optionally save generated graphs to files for reproducibility
4. Run full algorithm comparison on generated graphs

**Estimated effort**: ~150-200 lines

### Phase 4: Analysis and Visualization
**Goal**: Produce plots and tables matching paper format

**Tasks**:
1. Aggregate results by |V| groups
2. Compute relative density (relative to best solution)
3. Generate plots:
   - Solution quality (density) vs. |V|
   - Runtime vs. |V|
   - ILP success rate
4. Generate summary table (as in paper Table 1)

**Tools**: Python for analysis

**Python Environment**:
- **Virtual environment name**: `venv-replication`
- **Setup**:
  ```bash
  cd experiments/replication
  python -m venv venv-replication
  source venv-replication/bin/activate
  pip install -r requirements.txt
  ```
- **Dependencies**: pandas, numpy, matplotlib, seaborn, tabulate

**Usage**:
```bash
source venv-replication/bin/activate  # Activate venv
python analyze.py                      # Run analysis
deactivate                             # Deactivate when done
```

**Estimated effort**: ~200-300 lines (Python)

### Optional Phase 5: Planarization Method Integration
**Goal**: Test subgraph algorithms within planarization method (F4 from paper)

**Tasks**:
1. Use `SubgraphPlanarizer` class (already exists)
2. Test with different subgraph algorithms
3. Compare crossing numbers
4. Test with simple vs. state-of-the-art insertion methods

**Reference**: See `doc/examples/basic/subgraph-planarizer.cpp`

**Estimated effort**: ~100 lines

## Key OGDF APIs to Use

### Graph I/O
```cpp
#include <ogdf/fileformats/GraphIO.h>
Graph G;
GraphIO::read(G, "path/to/graph.gml", GraphIO::readGML);
```

### Planarity Testing
```cpp
#include <ogdf/basic/extended_graph_alg.h>
bool planar = isPlanar(G);
```

### Algorithm Usage Pattern
```cpp
#include <ogdf/planarity/PlanarSubgraphCactus.h>
Graph G;
// ... load graph ...
PlanarSubgraphCactus<int> cactus;
List<edge> delEdges;
cactus.call(G, delEdges);
// G remains unchanged, delEdges contains edges to remove
```

### Making Graph Maximal
```cpp
#include <ogdf/planarity/MaximalPlanarSubgraphSimple.h>
#include <ogdf/planarity/PlanarSubgraphCactus.h>

PlanarSubgraphCactus<int> cactus;
MaximalPlanarSubgraphSimple<int> cPlus(cactus);
List<edge> delEdges;
cPlus.call(G, delEdges);
```

### Timing
```cpp
#include <chrono>
auto start = std::chrono::high_resolution_clock::now();
// ... run algorithm ...
auto end = std::chrono::high_resolution_clock::now();
double seconds = std::chrono::duration<double>(end - start).count();
```

### Graph Generators
```cpp
#include <ogdf/basic/graph_generators.h>
Graph G;
randomRegularGraph(G, n, d);  // n nodes, degree d
preferentialAttachmentGraph(G, n, minDegree);  // Barabási-Albert
```

## Expected Findings (from Paper)

The paper reports:
- **F1**: C+ yields best solutions (highest density)
- **F2**: BM gives better solutions than C; both are very fast
- **F3**: ILP only works for small graphs; expanders are hardest
- **F4**: Larger subgraphs → fewer crossings in planarization (less pronounced with modern methods)

Our replication should verify these findings or note discrepancies.

## Success Criteria

**Minimum viable replication**:
1. ✅ Run all 6 algorithms on North and Rome benchmarks
2. ✅ Generate and test on BaAl and Regular synthetic graphs
3. ✅ Produce density and runtime measurements
4. ✅ Verify F1 and F2 (algorithm quality and speed rankings)

**Stretch goals**:
5. Generate plots matching paper figures
6. Test ILP with timeout and measure success rate (F3)
7. Integrate with planarization method (F4)
8. Add SteinLib benchmarks

## Implementation Location

Suggested directory structure:
```
experiments/
  replication/
    main.cpp                 # Main experiment driver
    generate_graphs.cpp      # Graph generation utility
    results/                 # Output directory for CSV files
    plots/                   # Output directory for plots
    CMakeLists.txt          # Build configuration
```

Or alternatively, extend the existing test structure:
```
test/src/planarity/
  planar-subgraph-replication.cpp
```

## Timeline Estimate

- Phase 1 (Basic harness): 2-4 hours
- Phase 2 (All algorithms): 2-3 hours
- Phase 3 (Graph generation): 3-5 hours
- Phase 4 (Analysis): 4-6 hours
- **Total**: 11-18 hours of development time

Plus additional time for:
- Running experiments (hours to days depending on graph sizes and ILP timeout)
- Debugging and validation
- Writing up results

## Notes

1. **Memory limit**: Paper uses 4GB per process; we may not need to enforce this unless testing very large graphs
2. **ILP dependency**: MaximumPlanarSubgraph requires COIN-OR/ABACUS (included with OGDF)
3. **Randomness**: For algorithms with randomness (Nï, BM with randomness), set seed for reproducibility
4. **Graph filtering**: Many graphs in Rome/North may already be planar; filter these out
5. **Verification**: Always verify resulting graph is planar and (for maximal algorithms) that adding any deleted edge would violate planarity
6. **Multi-core**: Paper uses single core; ensure algorithms run single-threaded

## Next Steps

1. Review this plan with user
2. Start with Phase 1: basic test harness on North/Rome
3. Validate approach with small subset of data
4. Expand to full benchmark suite
5. Generate artificial graphs
6. Analyze results and compare with paper
