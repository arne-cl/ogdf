#!/usr/bin/env python3
"""
Streamlit Visualization App for Planar Subgraph Algorithms

This app uses ogdf-python to run planar subgraph algorithms and visualize
the results interactively.
"""

import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import sys
import time

# Add ogdf-python to path if needed
sys.path.insert(0, str(Path(__file__).parent.parent / "ogdf-python" / "src"))

try:
    from ogdf_python import ogdf, cppinclude, cppyy
except ImportError:
    st.error("ogdf-python not found! Please install it or check the path.")
    st.stop()

# Include OGDF headers
cppinclude("ogdf/basic/graph_generators/randomized.h")
cppinclude("ogdf/fileformats/GraphIO.h")
cppinclude("ogdf/planarity/PlanarSubgraphBoyerMyrvold.h")
cppinclude("ogdf/planarity/PlanarSubgraphCactus.h")
cppinclude("ogdf/planarity/MaximalPlanarSubgraphSimple.h")
cppinclude("ogdf/basic/simple_graph_alg.h")
cppinclude("ogdf/basic/extended_graph_alg.h")

# Page config (must come before other streamlit commands)
st.set_page_config(
    page_title="Planar Subgraph Visualizer",
    page_icon="🕸️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Instantiate the template classes we need
# (done after st.set_page_config to avoid display issues)
if 'templates_loaded' not in st.session_state:
    _ = cppyy.gbl.ogdf.MaximalPlanarSubgraphSimple[int]
    _ = cppyy.gbl.ogdf.PlanarSubgraphCactus[int]
    st.session_state['templates_loaded'] = True

st.title("🕸️ Planar Subgraph Algorithm Visualizer")
st.markdown("Interactive visualization of maximal planar subgraph algorithms from Chimani et al. (2016)")

# ==============================================================================
# Utility Functions
# ==============================================================================

def ogdf_to_networkx(G_ogdf):
    """Convert OGDF Graph to NetworkX Graph."""
    G_nx = nx.Graph()

    # Add nodes
    for node in G_ogdf.nodes:
        G_nx.add_node(node.index())

    # Add edges
    for edge in G_ogdf.edges:
        G_nx.add_edge(edge.source().index(), edge.target().index())

    return G_nx

def get_deleted_edges(G_ogdf, delEdges_list):
    """Convert OGDF List<edge> to list of (source, target) tuples."""
    deleted = []
    for edge in delEdges_list:
        deleted.append((edge.source().index(), edge.target().index()))
    return deleted

def run_algorithm(G, algo_name):
    """Run a planar subgraph algorithm and return deleted edges and runtime."""
    start_time = time.time()

    delEdges = ogdf.List[ogdf.edge]()

    try:
        if algo_name == "BM":
            module = ogdf.PlanarSubgraphBoyerMyrvold()
            module.call(G, delEdges)
        elif algo_name == "BM+":
            bm = ogdf.PlanarSubgraphBoyerMyrvold()
            bm.__python_owns__ = False
            module = ogdf.MaximalPlanarSubgraphSimple[int](bm)
            module.call(G, delEdges)
        elif algo_name == "C":
            module = ogdf.PlanarSubgraphCactus[int]()
            module.call(G, delEdges)
        elif algo_name == "C+":
            cactus = ogdf.PlanarSubgraphCactus[int]()
            cactus.__python_owns__ = False
            module = ogdf.MaximalPlanarSubgraphSimple[int](cactus)
            module.call(G, delEdges)
        elif algo_name == "Ni":
            module = ogdf.MaximalPlanarSubgraphSimple[int]()
            module.call(G, delEdges)
        else:
            raise ValueError(f"Unknown algorithm: {algo_name}")

        runtime = time.time() - start_time
        deleted = get_deleted_edges(G, delEdges)

        return {
            'deleted_edges': deleted,
            'num_deleted': len(deleted),
            'runtime': runtime,
            'status': 'success'
        }
    except Exception as e:
        return {
            'deleted_edges': [],
            'num_deleted': 0,
            'runtime': time.time() - start_time,
            'status': f'error: {str(e)}'
        }

def plot_graph(G_nx, deleted_edges=None, title="Graph", ax=None, show_deleted=True,
               pos=None, node_size=300, font_size=8, subgraph_only=False):
    """Plot a NetworkX graph with optional highlighted deleted edges.

    Args:
        G_nx: NetworkX graph to plot
        deleted_edges: List of edges that were deleted
        title: Title for the plot
        ax: Matplotlib axis to plot on
        show_deleted: Whether to show deleted edges (in red)
        pos: Node positions (if None, will be computed)
        node_size: Size of nodes
        font_size: Font size for labels
        subgraph_only: If True, create a subgraph without deleted edges and use planar layout
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 8))

    # Create subgraph if requested
    if subgraph_only and deleted_edges:
        deleted_set = set(deleted_edges) | set((v, u) for u, v in deleted_edges)
        kept_edges = [(u, v) for u, v in G_nx.edges() if (u, v) not in deleted_set]
        G_to_plot = nx.Graph()
        G_to_plot.add_nodes_from(G_nx.nodes())
        G_to_plot.add_edges_from(kept_edges)
    else:
        G_to_plot = G_nx

    # Compute layout if not provided
    if pos is None:
        try:
            if nx.is_planar(G_to_plot):
                pos = nx.planar_layout(G_to_plot)
            else:
                pos = nx.spring_layout(G_to_plot, k=1/np.sqrt(max(len(G_to_plot.nodes()), 1)), iterations=50)
        except:
            pos = nx.spring_layout(G_to_plot, k=1/np.sqrt(max(len(G_to_plot.nodes()), 1)), iterations=50)

    # Separate edges into kept and deleted
    if deleted_edges and show_deleted and not subgraph_only:
        deleted_set = set(deleted_edges) | set((v, u) for u, v in deleted_edges)
        kept_edges = [(u, v) for u, v in G_nx.edges() if (u, v) not in deleted_set]

        # Draw kept edges (green)
        nx.draw_networkx_edges(G_nx, pos, edgelist=kept_edges,
                              edge_color='green', width=2, alpha=0.6, ax=ax)

        # Draw deleted edges (red, dashed)
        nx.draw_networkx_edges(G_nx, pos, edgelist=deleted_edges,
                              edge_color='red', width=2, alpha=0.8,
                              style='dashed', ax=ax)
    else:
        # Draw all edges normally (blue for planar subgraph)
        edge_color = 'blue' if subgraph_only else 'black'
        nx.draw_networkx_edges(G_to_plot, pos, edge_color=edge_color,
                              width=2, alpha=0.6, ax=ax)

    # Draw nodes
    nx.draw_networkx_nodes(G_to_plot, pos, node_color='lightblue',
                          node_size=node_size, ax=ax, edgecolors='black', linewidths=1.5)

    # Draw labels for small graphs
    if len(G_to_plot.nodes()) <= 50:
        nx.draw_networkx_labels(G_to_plot, pos, font_size=font_size, ax=ax)

    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.axis('off')

    return pos

# ==============================================================================
# Sidebar: Graph Selection and Generation
# ==============================================================================

st.sidebar.header("Graph Selection")

# Clear graph button
if st.sidebar.button("🗑️ Clear Current Graph"):
    st.session_state['G_ogdf'] = None
    st.session_state['graph_name'] = ""
    st.session_state['graph_n'] = 0
    st.session_state['graph_m'] = 0
    if 'results' in st.session_state:
        del st.session_state['results']
    if 'G_nx' in st.session_state:
        del st.session_state['G_nx']
    st.rerun()

# Initialize session state for graph storage
if 'G_ogdf' not in st.session_state:
    st.session_state['G_ogdf'] = None
if 'graph_name' not in st.session_state:
    st.session_state['graph_name'] = ""
if 'graph_n' not in st.session_state:
    st.session_state['graph_n'] = 0
if 'graph_m' not in st.session_state:
    st.session_state['graph_m'] = 0

graph_source = st.sidebar.radio(
    "Graph Source",
    ["Generate Random", "Load from Benchmark"],
    index=0
)

if graph_source == "Generate Random":
    st.sidebar.subheader("Random Graph Parameters")

    gen_type = st.sidebar.selectbox(
        "Generator Type",
        ["Barabási-Albert (Scale-Free)", "Random Regular", "Random Graph", "Planar Triconnected"]
    )

    n = st.sidebar.slider("Number of nodes (n)", 10, 100, 30)

    if gen_type == "Barabási-Albert (Scale-Free)":
        m = st.sidebar.slider("Min degree", 1, 10, 3)
        if st.sidebar.button("Generate Graph"):
            G = ogdf.Graph()
            ogdf.preferentialAttachmentGraph(G, n, m)
            ogdf.makeSimpleUndirected(G)
            ogdf.makeConnected(G)
            st.session_state['G_ogdf'] = G
            st.session_state['graph_name'] = f"BA(n={n}, m={m})"
            st.session_state['graph_n'] = G.numberOfNodes()
            st.session_state['graph_m'] = G.numberOfEdges()
            st.rerun()

    elif gen_type == "Random Regular":
        d = st.sidebar.slider("Degree", 2, min(20, n-1), 4, step=2)
        if st.sidebar.button("Generate Graph"):
            G = ogdf.Graph()
            try:
                ogdf.randomRegularGraph(G, n, d)
                st.session_state['G_ogdf'] = G
                st.session_state['graph_name'] = f"Regular(n={n}, d={d})"
                st.session_state['graph_n'] = G.numberOfNodes()
                st.session_state['graph_m'] = G.numberOfEdges()
                st.rerun()
            except Exception as e:
                st.error(f"Failed to generate: {e}")

    elif gen_type == "Random Graph":
        m = st.sidebar.slider("Number of edges (m)", n-1, n*(n-1)//2, min(n*2, n*(n-1)//2))
        if st.sidebar.button("Generate Graph"):
            G = ogdf.Graph()
            ogdf.randomSimpleGraph(G, n, m)
            ogdf.makeConnected(G)
            st.session_state['G_ogdf'] = G
            st.session_state['graph_name'] = f"Random(n={n}, m={m})"
            st.session_state['graph_n'] = G.numberOfNodes()
            st.session_state['graph_m'] = G.numberOfEdges()
            st.rerun()

    elif gen_type == "Planar Triconnected":
        m = st.sidebar.slider("Number of edges (m)", n, min(3*n-6, n*(n-1)//2), min(2*n, 3*n-6))
        if st.sidebar.button("Generate Graph"):
            G = ogdf.Graph()
            ogdf.randomPlanarTriconnectedGraph(G, n, m)
            st.session_state['G_ogdf'] = G
            st.session_state['graph_name'] = f"PlanarTri(n={n}, m={m})"
            st.session_state['graph_n'] = G.numberOfNodes()
            st.session_state['graph_m'] = G.numberOfEdges()
            st.rerun()

elif graph_source == "Load from Benchmark":
    st.sidebar.subheader("Benchmark Graphs")

    benchmark_dir = Path(__file__).parent.parent.parent / "test" / "resources"

    benchmark_set = st.sidebar.selectbox("Benchmark Set", ["north", "rome"])
    benchmark_path = benchmark_dir / benchmark_set

    if benchmark_path.exists():
        graph_files = sorted(list(benchmark_path.glob("*.gml")))

        if graph_files:
            selected_file = st.sidebar.selectbox(
                "Select Graph",
                graph_files,
                format_func=lambda x: x.name
            )

            if st.sidebar.button("Load Graph"):
                G = ogdf.Graph()
                try:
                    ogdf.GraphIO.read(G, str(selected_file))
                    ogdf.makeSimpleUndirected(G)
                    ogdf.makeConnected(G)
                    st.session_state['G_ogdf'] = G
                    st.session_state['graph_name'] = selected_file.name
                    st.session_state['graph_n'] = G.numberOfNodes()
                    st.session_state['graph_m'] = G.numberOfEdges()
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to load: {e}")
        else:
            st.sidebar.warning(f"No .gml files found in {benchmark_path}")
    else:
        st.sidebar.error(f"Benchmark directory not found: {benchmark_path}")

# ==============================================================================
# Main Content: Algorithm Execution and Visualization
# ==============================================================================

# Retrieve graph from session state
G = st.session_state.get('G_ogdf')
graph_name = st.session_state.get('graph_name', "")
n = st.session_state.get('graph_n', 0)
m = st.session_state.get('graph_m', 0)

if G is not None and n > 0:
    # Display graph info
    st.header(f"Graph: {graph_name}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Nodes", n)
    with col2:
        st.metric("Edges", m)
    with col3:
        density = m / n if n > 0 else 0
        st.metric("Density (m/n)", f"{density:.2f}")

    # Check if planar
    is_planar = ogdf.isPlanar(G)
    if is_planar:
        st.success("✓ This graph is already planar!")
    else:
        st.info("✗ This graph is non-planar")

    # Convert to NetworkX for visualization
    G_nx = ogdf_to_networkx(G)

    # Algorithm selection
    st.sidebar.header("Algorithm Settings")

    algorithms = st.sidebar.multiselect(
        "Select Algorithms to Run",
        ["BM", "BM+", "C", "C+", "Ni"],
        default=["BM", "BM+", "C", "C+", "Ni"]
    )

    show_deleted = st.sidebar.checkbox("Show deleted edges", value=True)

    if st.sidebar.button("Run Algorithms", type="primary"):
        st.header("Algorithm Results")

        # Run all selected algorithms
        results = {}
        for algo in algorithms:
            with st.spinner(f"Running {algo}..."):
                # Create a fresh copy of the graph for each algorithm
                G_copy = ogdf.Graph()
                for node in G.nodes:
                    G_copy.newNode()
                for edge in G.edges:
                    G_copy.newEdge(
                        G_copy.nodes[edge.source().index()],
                        G_copy.nodes[edge.target().index()]
                    )

                results[algo] = run_algorithm(G_copy, algo)

        # Store results in session state
        st.session_state['results'] = results
        st.session_state['G_nx'] = G_nx
        st.session_state['show_deleted'] = show_deleted

    # Display results if available
    if 'results' in st.session_state:
        results = st.session_state['results']
        G_nx = st.session_state['G_nx']
        show_deleted = st.session_state['show_deleted']

        # Summary table
        st.subheader("Summary Statistics")

        summary_data = []
        for algo, result in results.items():
            remaining_edges = m - result['num_deleted']
            subgraph_density = remaining_edges / n if n > 0 else 0

            summary_data.append({
                'Algorithm': algo,
                'Deleted Edges': result['num_deleted'],
                'Remaining Edges': remaining_edges,
                'Subgraph Density': f"{subgraph_density:.3f}",
                'Runtime (s)': f"{result['runtime']:.4f}",
                'Status': result['status']
            })

        st.dataframe(summary_data, use_container_width=True)

        # Visualization
        st.subheader("Visualizations")

        # Compute layout once for consistency
        try:
            if nx.is_planar(G_nx):
                pos = nx.planar_layout(G_nx)
            else:
                pos = nx.spring_layout(G_nx, k=1/np.sqrt(len(G_nx.nodes())), iterations=50)
        except:
            pos = nx.spring_layout(G_nx, k=1/np.sqrt(len(G_nx.nodes())), iterations=50)

        # Display original graph
        st.markdown("#### Original Graph")
        fig_orig, ax_orig = plt.subplots(figsize=(8, 8))
        plot_graph(G_nx, title=f"Original Graph (n={n}, m={m})", ax=ax_orig, pos=pos)
        st.pyplot(fig_orig)
        plt.close(fig_orig)

        # Display algorithm results in a grid
        st.markdown("#### Algorithm Results")

        for algo, result in results.items():
            st.markdown(f"##### {algo}")

            remaining = m - result['num_deleted']
            density = remaining / n if n > 0 else 0

            # Create two columns for side-by-side visualization
            col_left, col_right = st.columns(2)

            with col_left:
                st.markdown("**Original Graph with Deleted Edges**")
                fig1, ax1 = plt.subplots(figsize=(6, 6))
                plot_graph(
                    G_nx,
                    deleted_edges=result['deleted_edges'],
                    title=f"{algo}: Original with Deletions",
                    ax=ax1,
                    show_deleted=show_deleted,
                    pos=pos,
                    node_size=200,
                    font_size=7,
                    subgraph_only=False
                )
                st.pyplot(fig1)
                plt.close(fig1)

            with col_right:
                st.markdown("**Planar Subgraph (Deleted Edges Removed)**")
                fig2, ax2 = plt.subplots(figsize=(6, 6))
                plot_graph(
                    G_nx,
                    deleted_edges=result['deleted_edges'],
                    title=f"{algo}: Planar Subgraph",
                    ax=ax2,
                    show_deleted=False,
                    pos=None,  # Compute new layout for planar subgraph
                    node_size=200,
                    font_size=7,
                    subgraph_only=True
                )
                st.pyplot(fig2)
                plt.close(fig2)

            # Show details in an expander
            with st.expander(f"Details for {algo}"):
                col_a, col_b, col_c, col_d = st.columns(4)
                with col_a:
                    st.metric("Deleted Edges", result['num_deleted'])
                with col_b:
                    st.metric("Remaining Edges", remaining)
                with col_c:
                    st.metric("Subgraph Density", f"{density:.3f}")
                with col_d:
                    st.metric("Runtime (s)", f"{result['runtime']:.4f}")
                st.write(f"**Status:** {result['status']}")

            st.markdown("---")  # Separator between algorithms

else:
    st.info("👈 Select or generate a graph from the sidebar to begin")

    st.markdown("""
    ### How to use this app:

    1. **Select a graph source** (Generate Random or Load from Benchmark)
    2. **Configure parameters** and generate/load a graph
    3. **Select algorithms** to run (BM, BM+, C, C+, Ni)
    4. **Click "Run Algorithms"** to execute and visualize

    ### Algorithm Legend:
    - **BM**: Boyer-Myrvold (fast, non-maximal)
    - **BM+**: BM + maximal extension
    - **C**: Cactus (7/18 approximation)
    - **C+**: Cactus + maximal extension
    - **Ni**: Naive maximal algorithm

    ### Visualization:
    For each algorithm, you'll see two side-by-side visualizations:
    - **Left**: Original graph with deleted edges highlighted
      - 🟢 **Green edges**: Kept in planar subgraph
      - 🔴 **Red dashed edges**: Deleted edges
    - **Right**: Planar subgraph only (deleted edges removed)
      - 🔵 **Blue edges**: Edges in the planar subgraph
      - Uses planar layout algorithm for crossing-free visualization (when possible)
    """)

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("**Chimani et al. (2016) Replication**")
st.sidebar.markdown("OGDF Planar Subgraph Algorithms")
