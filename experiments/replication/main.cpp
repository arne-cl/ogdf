/**
 * @file main.cpp
 * @brief Phase 2: Full algorithm comparison for replicating Chimani et al. (2016)
 *
 * This program loads graphs from North and Rome benchmarks, filters out
 * planar graphs, and runs 5 algorithms from the paper to compute
 * maximal planar subgraphs (ILP excluded due to solver requirements).
 */

#include <ogdf/basic/Graph.h>
#include <ogdf/basic/extended_graph_alg.h>
#include <ogdf/basic/simple_graph_alg.h>
#include <ogdf/fileformats/GraphIO.h>
#include <ogdf/planarity/MaximalPlanarSubgraphSimple.h>
#include <ogdf/planarity/PlanarSubgraphBoyerMyrvold.h>
#include <ogdf/planarity/PlanarSubgraphCactus.h>

#include <chrono>
#include <filesystem>
#include <fstream>
#include <future>
#include <iostream>
#include <memory>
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
	std::string status; // "success", "timeout", or error message
};

/**
 * @brief Generic algorithm runner with timing and verification
 *
 * @param G The input graph
 * @param graphName Name of the graph for reporting
 * @param algorithmName Name of the algorithm
 * @param module The planar subgraph module to run
 * @return Result structure with performance metrics
 */
template<typename TCost>
Result runAlgorithm(const Graph& G, const std::string& graphName, const std::string& algorithmName,
		PlanarSubgraphModule<TCost>& module) {
	Result result;
	result.graphName = graphName;
	result.n = G.numberOfNodes();
	result.m = G.numberOfEdges();
	result.algorithm = algorithmName;

	// Create a copy of the graph to work with
	Graph GCopy = G;

	// Measure runtime
	auto start = std::chrono::high_resolution_clock::now();

	List<edge> delEdges;
	try {
		module.call(GCopy, delEdges);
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
 * @brief Run algorithm with timeout support (for ILP)
 *
 * @param G The input graph
 * @param graphName Name of the graph
 * @param algorithmName Name of the algorithm
 * @param module The planar subgraph module to run
 * @param timeoutSeconds Maximum time to run (0 = no timeout)
 * @return Result structure with performance metrics
 */
template<typename TCost>
Result runAlgorithmWithTimeout(const Graph& G, const std::string& graphName,
		const std::string& algorithmName, PlanarSubgraphModule<TCost>& module, int timeoutSeconds) {
	if (timeoutSeconds <= 0) {
		return runAlgorithm(G, graphName, algorithmName, module);
	}

	// Run algorithm in separate thread with timeout
	auto future = std::async(std::launch::async, [&]() {
		return runAlgorithm(G, graphName, algorithmName, module);
	});

	auto status = future.wait_for(std::chrono::seconds(timeoutSeconds));

	if (status == std::future_status::timeout) {
		Result result;
		result.graphName = graphName;
		result.n = G.numberOfNodes();
		result.m = G.numberOfEdges();
		result.algorithm = algorithmName;
		result.runtimeSec = timeoutSeconds;
		result.deletedEdges = -1;
		result.subgraphDensity = -1.0;
		result.status = "timeout";
		return result;
	} else {
		return future.get();
	}
}

/**
 * @brief Run all algorithms on a graph (BM, BM+, C, C+, Ni)
 *
 * @param G The input graph (must be simple, connected, and non-planar)
 * @param graphName Name of the graph
 * @return Vector of results for all algorithms
 */
std::vector<Result> runAllAlgorithms(const Graph& G, const std::string& graphName) {
	std::vector<Result> results;

	// BM (Boyer-Myrvold)
	{
		PlanarSubgraphBoyerMyrvold bm;
		results.push_back(runAlgorithm(G, graphName, "BM", bm));
	}

	// BM+ (Boyer-Myrvold + Maximal extension)
	{
		PlanarSubgraphBoyerMyrvold bm;
		MaximalPlanarSubgraphSimple<int> bmPlus(bm);
		results.push_back(runAlgorithm(G, graphName, "BM+", bmPlus));
	}

	// C (Cactus)
	{
		PlanarSubgraphCactus<int> cactus;
		results.push_back(runAlgorithm(G, graphName, "C", cactus));
	}

	// C+ (Cactus + Maximal extension)
	{
		PlanarSubgraphCactus<int> cactus;
		MaximalPlanarSubgraphSimple<int> cPlus(cactus);
		results.push_back(runAlgorithm(G, graphName, "C+", cPlus));
	}

	// Nï (Naive)
	{
		MaximalPlanarSubgraphSimple<int> naive;
		results.push_back(runAlgorithm(G, graphName, "Ni", naive));
	}

	// ILP (Exact) - SKIPPED: Requires CPLEX/COIN-OR solver configuration
	// {
	// 	MaximumPlanarSubgraph<int> ilp;
	// 	constexpr int ILP_TIMEOUT = 600; // 10 minutes
	// 	results.push_back(runAlgorithmWithTimeout(G, graphName, "ILP", ilp, ILP_TIMEOUT));
	// }

	return results;
}

/**
 * @brief Load and process a single graph file with all algorithms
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

	std::cout << " [NON-PLANAR]" << std::endl;

	// Run all algorithms
	auto algorithmResults = runAllAlgorithms(G, graphName);
	for (const auto& result : algorithmResults) {
		results.push_back(result);
		std::cout << "  " << result.algorithm << ": "
				  << "t=" << result.runtimeSec << "s, "
				  << "del=" << result.deletedEdges << ", "
				  << "dens=" << result.subgraphDensity << " ["
				  << result.status << "]" << std::endl;
	}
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
 * @brief Print summary statistics by algorithm
 *
 * @param results Vector of all results
 */
void printSummary(const std::vector<Result>& results) {
	std::cout << "\n=== Summary by Algorithm ===" << std::endl;

	std::vector<std::string> algorithms = {"BM", "BM+", "C", "C+", "Ni"};

	for (const auto& algo : algorithms) {
		std::vector<Result> algoResults;
		for (const auto& r : results) {
			if (r.algorithm == algo) {
				algoResults.push_back(r);
			}
		}

		if (algoResults.empty()) {
			continue;
		}

		int successCount = 0;
		int timeoutCount = 0;
		double totalTime = 0.0;
		double avgDensity = 0.0;
		int densityCount = 0;

		for (const auto& r : algoResults) {
			if (r.status == "success") {
				successCount++;
				totalTime += r.runtimeSec;
				if (r.subgraphDensity > 0) {
					avgDensity += r.subgraphDensity;
					densityCount++;
				}
			} else if (r.status == "timeout") {
				timeoutCount++;
			}
		}

		std::cout << algo << ": "
				  << successCount << "/" << algoResults.size() << " success";
		if (timeoutCount > 0) {
			std::cout << " (" << timeoutCount << " timeout)";
		}
		if (successCount > 0) {
			std::cout << ", avg_time=" << (totalTime / successCount) << "s";
			if (densityCount > 0) {
				std::cout << ", avg_density=" << (avgDensity / densityCount);
			}
		}
		std::cout << std::endl;
	}
}

/**
 * @brief Main function: Process North and Rome benchmarks with all algorithms
 */
int main() {
	std::cout << "=== Phase 2: Chimani et al. (2016) Replication ===" << std::endl;
	std::cout << "Algorithms: BM, BM+, C, C+, Ni" << std::endl;
	std::cout << "Note: ILP skipped (requires CPLEX/COIN-OR solver)" << std::endl;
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
	printSummary(results);

	// Write results to CSV
	writeResultsCSV(results, "results/phase2_results.csv");

	return 0;
}
