# Phase 4: Analysis and Visualization

This phase analyzes results from Phases 1-3 and generates publication-quality plots and summary tables.

## Requirements

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Or install individually:
```bash
pip install pandas numpy matplotlib seaborn tabulate
```

## Usage

1. **Run experiments** (if not already done):
   ```bash
   ./replication-phase1     # North/Rome benchmarks
   ./replication-phase3     # BaAl/Regular artificial graphs
   ```

2. **Run analysis**:
   ```bash
   cd experiments/replication
   python3 analyze.py
   ```

   Or make it executable:
   ```bash
   chmod +x analyze.py
   ./analyze.py
   ```

## Output

The script generates:

### Plots (in `plots/` directory)
- `{graphtype}_density.png` - Solution quality (density) vs. graph size
- `{graphtype}_runtime.png` - Runtime comparison vs. graph size
- `relative_density_boxplots.png` - Distribution of solution quality
- `algorithm_heatmap.png` - Performance comparison heatmap
- `runtime_vs_density.png` - Trade-off between speed and quality

### Tables (in `results/` directory)
- `summary_density.csv` - Average relative density by algorithm
- `summary_runtime.csv` - Average runtime by algorithm
- `summary_table.md` - Formatted markdown summary

### Console Output
- Summary statistics by graph type and algorithm
- Verification of paper findings (F1-F4)
- File locations

## Key Findings Verified

The script automatically checks for the following findings from Chimani et al. (2016):

- **F1**: C+ yields the best solutions (highest density)
- **F2**: BM gives better solutions than C; both are very fast
- **F3**: ILP only works for small graphs (requires Phase 5)
- **F4**: Planarization method (requires Phase 5)

## Customization

Edit `analyze.py` to customize:

- **Plot styling**: Modify `sns.set_theme()` parameters
- **Colors**: Change `ALGORITHM_COLORS` dictionary
- **Output directories**: Change `output_dir` parameters
- **Statistical tests**: Add custom analysis functions

## Example Output

```
=================================================================
Phase 4: Analysis and Visualization
Chimani et al. (2016) Replication Study
=================================================================

✓ Loaded 300 results from Phase 3 (BaAl/Regular)

📊 Total: 300 successful algorithm runs
   Algorithms: BM, BM+, C, C+, Ni
   Graph types: BaAl, Regular

=================================================================
BaAl Benchmark
=================================================================
BM   : n= 100, density=1.340±0.052, rel=0.897, time=0.0005s
BM+  : n= 100, density=1.450±0.048, rel=0.970, time=0.0234s
C    : n= 100, density=1.110±0.032, rel=0.743, time=0.0003s
C+   : n= 100, density=1.495±0.035, rel=1.000, time=0.0267s
Ni   : n= 100, density=1.481±0.041, rel=0.991, time=0.0511s

...
```

## Troubleshooting

**Missing data files:**
- Ensure you've run Phases 1 and/or 3 first
- Check that CSV files exist in `results/` directory

**Import errors:**
- Install missing packages: `pip install <package>`
- Use virtual environment: `python3 -m venv venv && source venv/bin/activate`

**Plotting issues:**
- On headless systems, set backend: `export MPLBACKEND=Agg`
- Check write permissions for `plots/` directory
