#!/usr/bin/env python3
"""
Streamlit Visualization App for Planar Subgraph Algorithms

This app uses ogdf-python to run planar subgraph algorithms and visualize
the results interactively.
"""

import streamlit as st
import networkx as nx
from pathlib import Path
import sys
import time
import tempfile
import os
import gc
import zipfile
import io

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
cppinclude("ogdf/layered/SugiyamaLayout.h")
cppinclude("ogdf/layered/MedianHeuristic.h")
cppinclude("ogdf/layered/OptimalHierarchyLayout.h")
cppinclude("ogdf/layered/OptimalRanking.h")
cppinclude("ogdf/basic/GraphAttributes.h")
cppinclude("ogdf/planarlayout/PlanarStraightLayout.h")
cppinclude("ogdf/planarlayout/PlanarDrawLayout.h")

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

def save_graph_to_gml(G_ogdf, filename):
    """Save OGDF graph to GML format and return the content as string."""
    temp_path = None
    try:
        fd, temp_path = tempfile.mkstemp(suffix='.gml', prefix='ogdf-')
        os.close(fd)

        ogdf.GraphIO.write(G_ogdf, temp_path)

        with open(temp_path, 'r') as f:
            gml_content = f.read()

        return gml_content
    except Exception as e:
        st.warning(f"Failed to save graph as GML: {e}")
        return None
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass

def create_download_zip(graph_name, G_original, results, G_nx, svgs_dict):
    """Create a zip file with all graphs and visualizations.

    Args:
        graph_name: Name of the graph
        G_original: Original OGDF graph
        results: Dictionary of algorithm results
        G_nx: NetworkX version of graph for edge iteration
        svgs_dict: Dictionary of {filename: svg_content}

    Returns:
        Bytes object containing the zip file
    """
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Save original graph in GML format
        gml_orig = save_graph_to_gml(G_original, "original.gml")
        if gml_orig:
            zip_file.writestr(f"{graph_name}_original.gml", gml_orig)

        # Save original graph SVG
        if 'original' in svgs_dict:
            zip_file.writestr(f"{graph_name}_original.svg", svgs_dict['original'])

        # Save each algorithm's results
        for algo, result in results.items():
            # Create planar subgraph OGDF graph (only kept edges)
            deleted_set = set(result['deleted_edges']) | set((v, u) for u, v in result['deleted_edges'])
            kept_edges = [(u, v) for u, v in G_nx.edges() if (u, v) not in deleted_set]

            G_planar_ogdf = ogdf.Graph()
            node_map_nx_to_ogdf = {}

            for nx_node in sorted(G_nx.nodes()):
                ogdf_node = G_planar_ogdf.newNode()
                node_map_nx_to_ogdf[nx_node] = ogdf_node

            for u, v in kept_edges:
                G_planar_ogdf.newEdge(node_map_nx_to_ogdf[u], node_map_nx_to_ogdf[v])

            # Save planar subgraph as GML
            gml_planar = save_graph_to_gml(G_planar_ogdf, f"{algo}_planar.gml")
            if gml_planar:
                zip_file.writestr(f"{graph_name}_{algo}_planar.gml", gml_planar)

            # Save SVGs
            if f"{algo}_with_deletions" in svgs_dict:
                zip_file.writestr(f"{graph_name}_{algo}_with_deletions.svg", svgs_dict[f"{algo}_with_deletions"])
            if f"{algo}_planar" in svgs_dict:
                zip_file.writestr(f"{graph_name}_{algo}_planar.svg", svgs_dict[f"{algo}_planar"])

            # Clean up
            del G_planar_ogdf
            gc.collect()

        # Add a README
        readme_content = f"""Graph Visualization Results
===========================

Graph: {graph_name}

This archive contains:

1. Original graph:
   - {graph_name}_original.gml (graph structure)
   - {graph_name}_original.svg (visualization)

2. For each algorithm (BM, BM+, C, C+, Ni):
   - {graph_name}_<algo>_planar.gml (planar subgraph)
   - {graph_name}_<algo>_with_deletions.svg (original with deleted edges in red)
   - {graph_name}_<algo>_planar.svg (planar subgraph only)

File formats:
- GML: Graph Modeling Language, can be imported into OGDF, NetworkX, Cytoscape, etc.
- SVG: Scalable Vector Graphics, can be viewed in any web browser or vector graphics editor

Generated by OGDF Planar Subgraph Visualizer
"""
        zip_file.writestr("README.txt", readme_content)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()

def render_ogdf_to_svg(G_ogdf, deleted_edges=None, show_deleted=True, use_planar_layout=False):
    """Render graph using OGDF's native SVG output.

    Args:
        G_ogdf: OGDF Graph object
        deleted_edges: List of (source_idx, target_idx) tuples of edges to highlight as deleted
        show_deleted: Whether to color deleted edges differently
        use_planar_layout: If True, use planar layout (guarantees no crossings for planar graphs)
                          If False, use hierarchical Sugiyama layout

    Returns:
        SVG string or None if rendering fails
    """
    temp_path = None
    G_copy = None
    try:
        # If using planar layout, we need to ensure graph is simple
        # Make a copy to avoid modifying the original
        if use_planar_layout:
            G_copy = ogdf.Graph()
            node_map = {}
            for node in G_ogdf.nodes:
                node_map[node] = G_copy.newNode()
            for edge in G_ogdf.edges:
                G_copy.newEdge(node_map[edge.source()], node_map[edge.target()])

            # Make the copy simple
            ogdf.makeSimple(G_copy)

            # Create GraphAttributes for the copy
            GA = ogdf.GraphAttributes(G_copy, ogdf.GraphAttributes.all)
        else:
            # For hierarchical layout, use original graph
            GA = ogdf.GraphAttributes(G_ogdf, ogdf.GraphAttributes.all)

        # Choose layout algorithm
        if use_planar_layout:
            # Use planar layout - guarantees crossing-free drawing for planar graphs
            try:
                # Try PlanarDrawLayout which is more stable than PlanarStraightLayout
                layout = ogdf.PlanarDrawLayout()
                layout.call(GA)
            except Exception as e:
                # If planar layout fails, fall back to Sugiyama
                st.warning(f"Planar layout failed, using hierarchical layout: {e}")
                SL = ogdf.SugiyamaLayout()
                SL.runs(1)
                SL.call(GA)
        else:
            # Use hierarchical layout (Sugiyama) - use default configuration for stability
            SL = ogdf.SugiyamaLayout()
            SL.runs(1)  # Single run for consistency
            SL.call(GA)

        # Color edges based on deletion status if requested
        if deleted_edges and show_deleted:
            deleted_set = set(deleted_edges) | set((v, u) for u, v in deleted_edges)
            # Use the appropriate graph for edge iteration
            graph_to_color = G_copy if use_planar_layout and G_copy else G_ogdf
            for edge in graph_to_color.edges:
                src_idx = edge.source().index()
                tgt_idx = edge.target().index()
                if (src_idx, tgt_idx) in deleted_set:
                    # Red for deleted edges
                    GA.strokeColor[edge] = ogdf.Color(255, 0, 0)  # Red
                    GA.strokeWidth[edge] = 2.5
                else:
                    # Green for kept edges
                    GA.strokeColor[edge] = ogdf.Color(0, 180, 0)  # Green
                    GA.strokeWidth[edge] = 2.0

        # Configure SVG settings
        svg_settings = ogdf.GraphIO.SVGSettings()
        svg_settings.margin(50)
        svg_settings.bezierInterpolation(False)

        # Write to temporary file and read back
        fd, temp_path = tempfile.mkstemp(suffix='.svg', prefix='ogdf-')
        os.close(fd)  # Close file descriptor immediately

        ogdf.GraphIO.drawSVG(GA, temp_path, svg_settings)

        with open(temp_path, 'r') as f:
            svg_content = f.read()

        return svg_content
    except Exception as e:
        import traceback
        st.warning(f"OGDF SVG rendering failed: {e}")
        st.text(traceback.format_exc())
        return None
    finally:
        # Clean up temp file
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass
        # Clean up copy graph if created
        if G_copy:
            try:
                del G_copy
            except:
                pass
        # Force garbage collection to clean up OGDF objects
        gc.collect()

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
        # Safety check for graph size
        if n > 200:
            st.error(f"Graph too large ({n} nodes). Please use graphs with ≤200 nodes to avoid memory issues.")
            st.stop()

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
        st.session_state['svgs'] = {}  # Will be populated during visualization

    # Display results if available
    if 'results' in st.session_state:
        results = st.session_state['results']
        G_nx = st.session_state['G_nx']
        show_deleted = st.session_state['show_deleted']

        # Initialize or retrieve SVG storage
        if 'svgs' not in st.session_state:
            st.session_state['svgs'] = {}
        svgs_dict = st.session_state['svgs']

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

        # Display original graph with OGDF rendering
        st.markdown("#### Original Graph")

        # Check if original graph is planar
        is_orig_planar = ogdf.isPlanar(G)
        layout_note = " *(planar layout)*" if is_orig_planar else " *(hierarchical layout)*"
        st.markdown(f"**Layout**: {layout_note}")

        svg_orig = render_ogdf_to_svg(G, deleted_edges=None, show_deleted=False, use_planar_layout=is_orig_planar)
        if svg_orig:
            svgs_dict['original'] = svg_orig
            st.markdown(svg_orig, unsafe_allow_html=True)
        else:
            st.error("Failed to render original graph with OGDF.")

        # Display algorithm results
        st.markdown("#### Algorithm Results")

        for algo, result in results.items():
            st.markdown(f"##### {algo}")

            remaining = m - result['num_deleted']
            density = remaining / n if n > 0 else 0

            # Two-column comparison for each algorithm
            col_left, col_right = st.columns(2)

            with col_left:
                st.markdown("**Original with Deleted Edges**")
                time.sleep(0.1)  # Small delay to avoid overwhelming OGDF
                if show_deleted:
                    svg_with_deletions = render_ogdf_to_svg(G, deleted_edges=result['deleted_edges'], show_deleted=True)
                else:
                    svg_with_deletions = render_ogdf_to_svg(G, deleted_edges=result['deleted_edges'], show_deleted=False)

                if svg_with_deletions:
                    svgs_dict[f"{algo}_with_deletions"] = svg_with_deletions
                    st.markdown(svg_with_deletions, unsafe_allow_html=True)
                else:
                    st.error(f"Failed to render {algo} with deletions")

            with col_right:
                st.markdown("**Planar Subgraph Only** *(planar layout - no crossings!)*")
                time.sleep(0.1)  # Small delay to avoid overwhelming OGDF

                # Create planar subgraph OGDF graph (only kept edges)
                deleted_set = set(result['deleted_edges']) | set((v, u) for u, v in result['deleted_edges'])
                kept_edges = [(u, v) for u, v in G_nx.edges() if (u, v) not in deleted_set]

                try:
                    G_planar_ogdf = ogdf.Graph()
                    node_map_nx_to_ogdf = {}

                    # Create nodes in OGDF graph
                    for nx_node in sorted(G_nx.nodes()):
                        ogdf_node = G_planar_ogdf.newNode()
                        node_map_nx_to_ogdf[nx_node] = ogdf_node

                    # Add only kept edges
                    for u, v in kept_edges:
                        G_planar_ogdf.newEdge(node_map_nx_to_ogdf[u], node_map_nx_to_ogdf[v])

                    # Render planar subgraph with OGDF using planar layout
                    svg_planar = render_ogdf_to_svg(G_planar_ogdf, deleted_edges=None, show_deleted=False, use_planar_layout=True)
                    if svg_planar:
                        svgs_dict[f"{algo}_planar"] = svg_planar
                        st.markdown(svg_planar, unsafe_allow_html=True)
                    else:
                        st.error(f"Failed to render {algo} planar subgraph")
                finally:
                    # Explicitly delete the planar graph and force cleanup
                    try:
                        del G_planar_ogdf
                        gc.collect()
                    except:
                        pass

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

            # Brief pause between algorithms to allow cleanup
            time.sleep(0.2)
            gc.collect()

        # Add download button at the end
        st.markdown("---")
        st.markdown("### Download Results")

        # Create sanitized filename
        safe_graph_name = "".join(c for c in graph_name if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_graph_name = safe_graph_name.replace(' ', '_')

        try:
            zip_data = create_download_zip(safe_graph_name, G, results, G_nx, svgs_dict)
            st.download_button(
                label="📦 Download All Results (ZIP)",
                data=zip_data,
                file_name=f"{safe_graph_name}_results.zip",
                mime="application/zip",
                help="Download a ZIP file containing all graphs (GML format) and visualizations (SVG format)"
            )
            st.success(f"✓ Ready to download {len(results)} algorithm results + original graph")
        except Exception as e:
            st.error(f"Failed to create download package: {e}")

else:
    st.info("👈 Select or generate a graph from the sidebar to begin")

    st.markdown("""
    ### How to use this app:

    1. **Select a graph source** (Generate Random or Load from Benchmark)
    2. **Configure parameters** and generate/load a graph
    3. **Select algorithms** to run (BM, BM+, C, C+, Ni)
    4. **Click "Run Algorithms"** to execute and visualize
    5. **Download results** as a ZIP file containing all graphs and visualizations

    ### Algorithm Legend:
    - **BM**: Boyer-Myrvold (fast, non-maximal)
    - **BM+**: BM + maximal extension
    - **C**: Cactus (7/18 approximation)
    - **C+**: Cactus + maximal extension
    - **Ni**: Naive maximal algorithm

    ### Visualization:
    All graphs are rendered using **OGDF's native SVG output**:
    - **Original graphs**: Planar layout if planar, otherwise Sugiyama hierarchical layout
    - **Planar subgraphs**: PlanarDrawLayout (guarantees **no crossing edges**)

    **Original Graph**: Shown once at the top with all edges.

    **Algorithm Results** (for each algorithm, two side-by-side views):
    - **Left**: Original graph with deleted edges highlighted (hierarchical layout)
      - 🟢 **Green edges**: Kept in planar subgraph
      - 🔴 **Red edges**: Deleted by the algorithm
    - **Right**: Planar subgraph only (deleted edges removed)
      - All edges shown in default color
      - Uses **planar layout** - guaranteed crossing-free!

    ### Download:
    Click the **"Download All Results"** button to get a ZIP file containing:
    - **GML files**: Graph structure in Graph Modeling Language format (importable to OGDF, NetworkX, Cytoscape)
    - **SVG files**: Vector graphics visualizations (viewable in browsers or vector editors)
    - **README.txt**: Description of all files in the archive

    This gives you a clear before/after comparison for each algorithm using consistent OGDF rendering.
    """)

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("**Chimani et al. (2016) Replication**")
st.sidebar.markdown("OGDF Planar Subgraph Algorithms")
