#!/usr/bin/env python3
"""
Phase 4: Analysis and Visualization for Chimani et al. (2016) Replication Study

This script analyzes results from Phases 1-3 and generates:
- Plots matching Figure 1 from the paper
- Summary tables matching Table 1 from the paper
- Statistical comparisons validating findings F1-F4
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import sys

# Configure plotting style
sns.set_theme(style="whitegrid", context="paper", palette="colorblind")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 10

# Algorithm order and colors (consistent across plots)
ALGORITHM_ORDER = ["BM", "BM+", "C", "C+", "Ni"]
ALGORITHM_COLORS = {
    "BM": "#1f77b4",    # blue
    "BM+": "#ff7f0e",   # orange
    "C": "#2ca02c",     # green
    "C+": "#d62728",    # red
    "Ni": "#9467bd"     # purple
}

def load_results(results_dir="results"):
    """Load all CSV result files."""
    results_path = Path(results_dir)

    dfs = []

    # Try to load Phase 1 results (North/Rome benchmarks)
    phase1_file = results_path / "phase1_results.csv"
    if phase1_file.exists():
        df1 = pd.read_csv(phase1_file)
        df1['phase'] = 'Phase1'
        df1['graph_type'] = df1['graph_name'].apply(lambda x: 'North' if 'north' in x.lower() else 'Rome')
        dfs.append(df1)
        print(f"✓ Loaded {len(df1)} results from Phase 1 (North/Rome)")
    else:
        print(f"⚠ Phase 1 results not found at {phase1_file}")

    # Try to load Phase 2 results (if exists)
    phase2_file = results_path / "phase2_results.csv"
    if phase2_file.exists():
        df2 = pd.read_csv(phase2_file)
        df2['phase'] = 'Phase2'
        df2['graph_type'] = df2['graph_name'].apply(lambda x: 'North' if 'north' in x.lower() else 'Rome')
        dfs.append(df2)
        print(f"✓ Loaded {len(df2)} results from Phase 2")

    # Load Phase 3 results (BaAl/Regular artificial graphs)
    phase3_file = results_path / "phase3_results.csv"
    if phase3_file.exists():
        df3 = pd.read_csv(phase3_file)
        df3['phase'] = 'Phase3'
        dfs.append(df3)
        print(f"✓ Loaded {len(df3)} results from Phase 3 (BaAl/Regular)")
    else:
        print(f"⚠ Phase 3 results not found at {phase3_file}")

    if not dfs:
        print("✗ No result files found!")
        return None

    # Combine all dataframes
    df = pd.concat(dfs, ignore_index=True)

    # Filter only successful runs
    df = df[df['status'] == 'success'].copy()

    print(f"\n📊 Total: {len(df)} successful algorithm runs")
    print(f"   Algorithms: {', '.join(df['algorithm'].unique())}")
    print(f"   Graph types: {', '.join(df['graph_type'].unique())}")

    return df

def add_derived_columns(df):
    """Add computed columns for analysis."""
    # Round |V| to nearest 10 for grouping (as in paper)
    df['n_rounded'] = (df['n'] / 10).round() * 10

    # Compute relative density (relative to best solution per graph)
    if 'graph_name' in df.columns:
        # Phase 1/2: group by graph_name
        group_cols = ['graph_name']
    else:
        # Phase 3: group by graph characteristics
        group_cols = ['graph_type', 'n', 'target_density', 'instance_num']

    df['max_density'] = df.groupby(group_cols)['subgraph_density'].transform('max')
    df['relative_density'] = df['subgraph_density'] / df['max_density']

    return df

def compute_summary_statistics(df):
    """Compute summary statistics by algorithm and graph type."""

    summary = []

    for graph_type in df['graph_type'].unique():
        df_type = df[df['graph_type'] == graph_type]

        print(f"\n{'='*60}")
        print(f"{graph_type} Benchmark")
        print(f"{'='*60}")

        for algo in ALGORITHM_ORDER:
            if algo not in df_type['algorithm'].unique():
                continue

            df_algo = df_type[df_type['algorithm'] == algo]

            stats = {
                'graph_type': graph_type,
                'algorithm': algo,
                'num_instances': len(df_algo),
                'avg_density': df_algo['subgraph_density'].mean(),
                'std_density': df_algo['subgraph_density'].std(),
                'avg_relative_density': df_algo['relative_density'].mean(),
                'avg_runtime': df_algo['runtime_sec'].mean(),
                'median_runtime': df_algo['runtime_sec'].median(),
                'max_runtime': df_algo['runtime_sec'].max(),
            }

            summary.append(stats)

            print(f"{algo:5s}: n={stats['num_instances']:4d}, "
                  f"density={stats['avg_density']:.3f}±{stats['std_density']:.3f}, "
                  f"rel={stats['avg_relative_density']:.3f}, "
                  f"time={stats['avg_runtime']:.4f}s")

    return pd.DataFrame(summary)

def plot_density_comparison(df, output_dir="plots"):
    """Generate density comparison plots by graph type."""
    Path(output_dir).mkdir(exist_ok=True)

    for graph_type in df['graph_type'].unique():
        df_type = df[df['graph_type'] == graph_type]

        # Group by n_rounded and algorithm
        grouped = df_type.groupby(['n_rounded', 'algorithm']).agg({
            'subgraph_density': ['mean', 'std'],
            'n': 'count'
        }).reset_index()

        grouped.columns = ['n_rounded', 'algorithm', 'density_mean', 'density_std', 'count']

        # Plot
        fig, ax = plt.subplots(figsize=(10, 6))

        for algo in ALGORITHM_ORDER:
            if algo not in grouped['algorithm'].unique():
                continue

            data = grouped[grouped['algorithm'] == algo]
            ax.plot(data['n_rounded'], data['density_mean'],
                   marker='o', label=algo, color=ALGORITHM_COLORS[algo], linewidth=2)
            ax.fill_between(data['n_rounded'],
                          data['density_mean'] - data['density_std'],
                          data['density_mean'] + data['density_std'],
                          alpha=0.2, color=ALGORITHM_COLORS[algo])

        ax.set_xlabel('Number of vertices |V|')
        ax.set_ylabel('Subgraph density (edges/vertices)')
        ax.set_title(f'{graph_type}: Solution Quality (Density)')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)

        filename = f"{output_dir}/{graph_type.lower()}_density.png"
        plt.tight_layout()
        plt.savefig(filename)
        print(f"✓ Saved plot: {filename}")
        plt.close()

def plot_runtime_comparison(df, output_dir="plots"):
    """Generate runtime comparison plots by graph type."""
    Path(output_dir).mkdir(exist_ok=True)

    for graph_type in df['graph_type'].unique():
        df_type = df[df['graph_type'] == graph_type]

        # Group by n_rounded and algorithm
        grouped = df_type.groupby(['n_rounded', 'algorithm']).agg({
            'runtime_sec': ['mean', 'std'],
            'n': 'count'
        }).reset_index()

        grouped.columns = ['n_rounded', 'algorithm', 'runtime_mean', 'runtime_std', 'count']

        # Plot with log scale
        fig, ax = plt.subplots(figsize=(10, 6))

        for algo in ALGORITHM_ORDER:
            if algo not in grouped['algorithm'].unique():
                continue

            data = grouped[grouped['algorithm'] == algo]
            ax.plot(data['n_rounded'], data['runtime_mean'],
                   marker='o', label=algo, color=ALGORITHM_COLORS[algo], linewidth=2)

        ax.set_xlabel('Number of vertices |V|')
        ax.set_ylabel('Runtime (seconds)')
        ax.set_title(f'{graph_type}: Runtime Comparison')
        ax.set_yscale('log')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3, which='both')

        filename = f"{output_dir}/{graph_type.lower()}_runtime.png"
        plt.tight_layout()
        plt.savefig(filename)
        print(f"✓ Saved plot: {filename}")
        plt.close()

def plot_relative_density_boxplots(df, output_dir="plots"):
    """Generate boxplots of relative density by algorithm."""
    Path(output_dir).mkdir(exist_ok=True)

    fig, axes = plt.subplots(1, len(df['graph_type'].unique()),
                             figsize=(5 * len(df['graph_type'].unique()), 6))

    if len(df['graph_type'].unique()) == 1:
        axes = [axes]

    for idx, graph_type in enumerate(sorted(df['graph_type'].unique())):
        df_type = df[df['graph_type'] == graph_type]

        # Filter to only algorithms present
        present_algos = [a for a in ALGORITHM_ORDER if a in df_type['algorithm'].unique()]
        df_type = df_type[df_type['algorithm'].isin(present_algos)]

        sns.boxplot(data=df_type, x='algorithm', y='relative_density',
                   order=present_algos, palette=ALGORITHM_COLORS, ax=axes[idx])

        axes[idx].set_xlabel('Algorithm')
        axes[idx].set_ylabel('Relative Density (vs. best)')
        axes[idx].set_title(f'{graph_type}')
        axes[idx].set_ylim([0, 1.05])
        axes[idx].axhline(y=1.0, color='red', linestyle='--', alpha=0.5, linewidth=1)
        axes[idx].grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    filename = f"{output_dir}/relative_density_boxplots.png"
    plt.savefig(filename)
    print(f"✓ Saved plot: {filename}")
    plt.close()

def plot_algorithm_comparison_heatmap(df, output_dir="plots"):
    """Generate heatmap comparing algorithm performance."""
    Path(output_dir).mkdir(exist_ok=True)

    # Compute average relative density by graph_type and algorithm
    pivot = df.groupby(['graph_type', 'algorithm'])['relative_density'].mean().reset_index()
    pivot = pivot.pivot(index='algorithm', columns='graph_type', values='relative_density')

    # Reorder rows
    pivot = pivot.reindex([a for a in ALGORITHM_ORDER if a in pivot.index])

    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(pivot, annot=True, fmt='.3f', cmap='RdYlGn',
                vmin=0.7, vmax=1.0, cbar_kws={'label': 'Relative Density'},
                linewidths=1, ax=ax)
    ax.set_title('Average Relative Density by Algorithm and Graph Type')
    ax.set_xlabel('Graph Type')
    ax.set_ylabel('Algorithm')

    plt.tight_layout()
    filename = f"{output_dir}/algorithm_heatmap.png"
    plt.savefig(filename)
    print(f"✓ Saved plot: {filename}")
    plt.close()

def plot_runtime_vs_density_scatter(df, output_dir="plots"):
    """Generate scatter plot of runtime vs. density trade-off."""
    Path(output_dir).mkdir(exist_ok=True)

    # Aggregate by algorithm and graph type
    agg = df.groupby(['graph_type', 'algorithm']).agg({
        'runtime_sec': 'mean',
        'relative_density': 'mean'
    }).reset_index()

    fig, ax = plt.subplots(figsize=(10, 6))

    for graph_type in agg['graph_type'].unique():
        data = agg[agg['graph_type'] == graph_type]

        for algo in ALGORITHM_ORDER:
            if algo not in data['algorithm'].unique():
                continue

            point = data[data['algorithm'] == algo]
            marker = 'o' if graph_type == 'BaAl' or graph_type == 'North' else 's'
            ax.scatter(point['runtime_sec'], point['relative_density'],
                      color=ALGORITHM_COLORS[algo], marker=marker, s=150,
                      label=f"{algo} ({graph_type})", alpha=0.7, edgecolors='black')

    ax.set_xlabel('Average Runtime (seconds)')
    ax.set_ylabel('Average Relative Density')
    ax.set_xscale('log')
    ax.set_title('Runtime vs. Solution Quality Trade-off')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)
    ax.axhline(y=1.0, color='red', linestyle='--', alpha=0.3)

    plt.tight_layout()
    filename = f"{output_dir}/runtime_vs_density.png"
    plt.savefig(filename)
    print(f"✓ Saved plot: {filename}")
    plt.close()

def generate_summary_table(summary_df, output_dir="results"):
    """Generate LaTeX and Markdown summary tables."""
    Path(output_dir).mkdir(exist_ok=True)

    # Create pivot table for density
    density_pivot = summary_df.pivot(index='algorithm',
                                     columns='graph_type',
                                     values='avg_relative_density')
    density_pivot = density_pivot.reindex([a for a in ALGORITHM_ORDER if a in density_pivot.index])

    # Create pivot table for runtime
    runtime_pivot = summary_df.pivot(index='algorithm',
                                     columns='graph_type',
                                     values='avg_runtime')
    runtime_pivot = runtime_pivot.reindex([a for a in ALGORITHM_ORDER if a in runtime_pivot.index])

    # Save as CSV
    density_pivot.to_csv(f"{output_dir}/summary_density.csv")
    runtime_pivot.to_csv(f"{output_dir}/summary_runtime.csv")
    print(f"✓ Saved tables: {output_dir}/summary_*.csv")

    # Generate Markdown table
    with open(f"{output_dir}/summary_table.md", 'w') as f:
        f.write("# Summary Results\n\n")
        f.write("## Average Relative Density (higher is better)\n\n")
        f.write(density_pivot.to_markdown(floatfmt=".3f"))
        f.write("\n\n## Average Runtime (seconds, lower is better)\n\n")
        f.write(runtime_pivot.to_markdown(floatfmt=".4f"))

    print(f"✓ Saved markdown: {output_dir}/summary_table.md")

    return density_pivot, runtime_pivot

def verify_findings(df, summary_df):
    """Verify key findings from the paper (F1-F4)."""
    print(f"\n{'='*60}")
    print("VERIFYING PAPER FINDINGS (F1-F4)")
    print(f"{'='*60}\n")

    # F1: C+ yields the best solutions
    best_algo = summary_df.groupby('algorithm')['avg_relative_density'].mean().idxmax()
    print(f"F1: Best algorithm by average relative density: {best_algo}")
    print(f"    {'✓ VERIFIED' if best_algo == 'C+' else '✗ DISCREPANCY'}: C+ should be best")

    # F2: BM and C are fastest
    fast_algos = summary_df.groupby('algorithm')['avg_runtime'].mean().nsmallest(2).index.tolist()
    print(f"\nF2: Fastest algorithms: {', '.join(fast_algos)}")
    print(f"    {'✓ VERIFIED' if set(fast_algos) == {'BM', 'C'} else '✗ DISCREPANCY'}: BM and C should be fastest")

    # Compare BM vs C for solution quality
    bm_density = summary_df[summary_df['algorithm'] == 'BM']['avg_relative_density'].mean()
    c_density = summary_df[summary_df['algorithm'] == 'C']['avg_relative_density'].mean()
    print(f"\nF2 (quality): BM density={bm_density:.3f}, C density={c_density:.3f}")
    print(f"    {'✓ VERIFIED' if bm_density > c_density else '✗ DISCREPANCY'}: BM should give better solutions than C")

    print("\nF3: ILP performance")
    print("    ⚠ SKIPPED: ILP not tested in this implementation")

    print("\nF4: Planarization method")
    print("    ⚠ NOT TESTED: Phase 5 required")

def main():
    """Main analysis pipeline."""
    print("="*60)
    print("Phase 4: Analysis and Visualization")
    print("Chimani et al. (2016) Replication Study")
    print("="*60)
    print()

    # Load data
    df = load_results()
    if df is None:
        sys.exit(1)

    # Add derived columns
    df = add_derived_columns(df)

    # Compute summary statistics
    summary_df = compute_summary_statistics(df)

    # Generate plots
    print(f"\n{'='*60}")
    print("GENERATING PLOTS")
    print(f"{'='*60}\n")

    plot_density_comparison(df)
    plot_runtime_comparison(df)
    plot_relative_density_boxplots(df)
    plot_algorithm_comparison_heatmap(df)
    plot_runtime_vs_density_scatter(df)

    # Generate tables
    print(f"\n{'='*60}")
    print("GENERATING SUMMARY TABLES")
    print(f"{'='*60}\n")

    density_pivot, runtime_pivot = generate_summary_table(summary_df)

    # Verify findings
    verify_findings(df, summary_df)

    print(f"\n{'='*60}")
    print("✓ PHASE 4 COMPLETE")
    print(f"{'='*60}")
    print("\nOutput files:")
    print("  - plots/*.png          : Visualization plots")
    print("  - results/summary_*.csv: Summary tables")
    print("  - results/summary_table.md: Formatted results")

if __name__ == "__main__":
    main()
