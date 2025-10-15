/**
 * @file main.cpp
 * @brief Phase 1: Basic test harness for replicating Chimani et al. (2016)
 *
 * This program loads graphs from North and Rome benchmarks, filters out
 * planar graphs, and runs the C+ algorithm (Cactus + Naive post-processing)
 * to compute maximal planar subgraphs.
 */

#include <ogdf/basic/Graph.h>
#include <ogdf/basic/extended_graph_alg.h>
#include <ogdf/basic/simple_graph_alg.h>
#include <ogdf/fileformats/GraphIO.h>
#include <ogdf/planarity/MaximalPlanarSubgraphSimple.h>
#include <ogdf/planarity/PlanarSubgraphCactus.h>

#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

using namespace ogdf;
namespace fs = std::filesystem;

/**
 * @brief Result data structure for algorithm execution
 */
struct Result {
	std::string graphName;
	int n; // number of vertices
	int m; // number of edges
	std::string algorithm;
	double runtimeSec;
	int deletedEdges;
	double subgraphDensity; // edges/vertices in resulting planar subgraph
	std::string status; // "success" or error message
};

/**
 * @brief Run C+ algorithm (Cactus + Naive post-processing) on a graph
 *
 * @param G The input graph (must be simple and connected)
 * @param graphName Name of the graph for reporting
 * @return Result structure with performance metrics
 */
Result runCPlus(const Graph& G, const std::string& graphName) {
	Result result;
	result.graphName = graphName;
	result.n = G.numberOfNodes();
	result.m = G.numberOfEdges();
	result.algorithm = "C+";

	// Create a copy of the graph to work with
	Graph GCopy;
	NodeArray<node> nodeMap(G);
	EdgeArray<edge> edgeMap(G);
	GCopy = G;

	// Initialize C+ algorithm (Cactus with maximal extension)
	PlanarSubgraphCactus<int> cactus;
	MaximalPlanarSubgraphSimple<int> cPlus(cactus);

	// Measure runtime
	auto start = std::chrono::high_resolution_clock::now();

	List<edge> delEdges;
	try {
		cPlus.call(GCopy, delEdges);
		auto end = std::chrono::high_resolution_clock::now();
		result.runtimeSec = std::chrono::duration<double>(end - start).count();

		result.deletedEdges = delEdges.size();
		int remainingEdges = result.m - result.deletedEdges;
		result.subgraphDensity = result.n > 0 ? static_cast<double>(remainingEdges) / result.n : 0.0;
		result.status = "success";

		// Verify planarity of result
		for (edge e : delEdges) {
			GCopy.delEdge(e);
		}
		if (!isPlanar(GCopy)) {
			result.status = "error: result is not planar";
		}
	} catch (const std::exception& e) {
		auto end = std::chrono::high_resolution_clock::now();
		result.runtimeSec = std::chrono::duration<double>(end - start).count();
		result.deletedEdges = -1;
		result.subgraphDensity = -1.0;
		result.status = std::string("error: ") + e.what();
	}

	return result;
}

/**
 * @brief Load and process a single graph file
 *
 * @param filePath Path to graph file
 * @param results Vector to append results to
 */
void processGraphFile(const fs::path& filePath, std::vector<Result>& results) {
	Graph G;
	std::string graphName = filePath.filename().string();

	std::cout << "Processing: " << graphName << std::flush;

	// Load graph
	try {
		if (!GraphIO::read(G, filePath.string())) {
			std::cout << " [FAILED TO READ]" << std::endl;
			return;
		}
	} catch (const std::exception& e) {
		std::cout << " [ERROR: " << e.what() << "]" << std::endl;
		return;
	}

	// Make graph simple and connected
	makeSimpleUndirected(G);
	makeConnected(G);

	int n = G.numberOfNodes();
	int m = G.numberOfEdges();

	std::cout << " (n=" << n << ", m=" << m << ")";

	// Filter out planar graphs
	if (isPlanar(G)) {
		std::cout << " [ALREADY PLANAR - SKIPPED]" << std::endl;
		return;
	}

	std::cout << " [NON-PLANAR]";

	// Run C+ algorithm
	Result result = runCPlus(G, graphName);
	results.push_back(result);

	std::cout << " - Runtime: " << result.runtimeSec << "s"
			  << ", Deleted: " << result.deletedEdges
			  << ", Density: " << result.subgraphDensity << std::endl;
}

/**
 * @brief Write results to CSV file
 *
 * @param results Vector of results
 * @param outputPath Path to output CSV file
 */
void writeResultsCSV(const std::vector<Result>& results, const std::string& outputPath) {
	std::ofstream out(outputPath);
	if (!out) {
		std::cerr << "Error: Could not open output file " << outputPath << std::endl;
		return;
	}

	// Write CSV header
	out << "graph_name,n,m,algorithm,runtime_sec,deleted_edges,subgraph_density,status\n";

	// Write data rows
	for (const auto& r : results) {
		out << r.graphName << ","
			<< r.n << ","
			<< r.m << ","
			<< r.algorithm << ","
			<< r.runtimeSec << ","
			<< r.deletedEdges << ","
			<< r.subgraphDensity << ","
			<< r.status << "\n";
	}

	out.close();
	std::cout << "\nResults written to: " << outputPath << std::endl;
}

/**
 * @brief Main function: Process North and Rome benchmarks with C+ algorithm
 */
int main() {
	std::cout << "=== Phase 1: Chimani et al. (2016) Replication ===" << std::endl;
	std::cout << "Algorithm: C+ (Cactus + Maximal extension)" << std::endl;
	std::cout << std::endl;

	std::vector<Result> results;

	// Define benchmark directories relative to repository root
	// Assuming we run from build/experiments/replication or experiments/replication
	std::vector<std::string> benchmarkDirs = {
		"../../../test/resources/north",
		"../../test/resources/north",
		"test/resources/north"
	};

	std::string northDir, romeDir;

	// Find the correct path
	for (const auto& dir : benchmarkDirs) {
		if (fs::exists(dir)) {
			northDir = dir;
			romeDir = northDir;
			romeDir.replace(romeDir.find("north"), 5, "rome");
			break;
		}
	}

	if (northDir.empty()) {
		std::cerr << "Error: Could not find test/resources/north directory" << std::endl;
		return 1;
	}

	// Process North benchmark
	std::cout << "Processing North benchmark from: " << northDir << std::endl;
	std::cout << "-----------------------------------------------" << std::endl;
	if (fs::exists(northDir)) {
		for (const auto& entry : fs::directory_iterator(northDir)) {
			if (entry.is_regular_file() && entry.path().extension() == ".gml") {
				processGraphFile(entry.path(), results);
			}
		}
	} else {
		std::cerr << "Warning: North directory not found: " << northDir << std::endl;
	}

	std::cout << std::endl;

	// Process Rome benchmark
	std::cout << "Processing Rome benchmark from: " << romeDir << std::endl;
	std::cout << "-----------------------------------------------" << std::endl;
	if (fs::exists(romeDir)) {
		for (const auto& entry : fs::directory_iterator(romeDir)) {
			if (entry.is_regular_file()) {
				// Rome files have .pun extension
				processGraphFile(entry.path(), results);
			}
		}
	} else {
		std::cerr << "Warning: Rome directory not found: " << romeDir << std::endl;
	}

	// Print summary
	std::cout << std::endl;
	std::cout << "=== Summary ===" << std::endl;
	std::cout << "Total graphs processed: " << results.size() << std::endl;

	if (!results.empty()) {
		double totalTime = 0.0;
		int successCount = 0;
		for (const auto& r : results) {
			totalTime += r.runtimeSec;
			if (r.status == "success") {
				successCount++;
			}
		}
		std::cout << "Successful runs: " << successCount << "/" << results.size() << std::endl;
		std::cout << "Total runtime: " << totalTime << " seconds" << std::endl;
		std::cout << "Average runtime: " << (totalTime / results.size()) << " seconds" << std::endl;
	}

	// Write results to CSV
	writeResultsCSV(results, "results/phase1_results.csv");

	return 0;
}
