/**
 * @file main-phase3.cpp
 * @brief Phase 3: Artificial graph generation and testing for Chimani et al. (2016)
 *
 * This program generates artificial graphs following the paper's specifications:
 * - BaAl: Scale-free graphs using Barabasi-Albert preferential attachment
 * - Regular: Random regular graphs (expander graphs w.h.p.)
 *
 * Both sets contain 20 instances for each combination of:
 * - |V| ∈ {10², 10³, 10⁴} = {100, 1000, 10000}
 * - |E|/|V| ∈ {2, 3, 5, 10, 20}
 */

#include <ogdf/basic/Graph.h>
#include <ogdf/basic/extended_graph_alg.h>
#include <ogdf/basic/graph_generators.h>
#include <ogdf/basic/simple_graph_alg.h>
#include <ogdf/planarity/MaximalPlanarSubgraphSimple.h>
#include <ogdf/planarity/PlanarSubgraphBoyerMyrvold.h>
#include <ogdf/planarity/PlanarSubgraphCactus.h>

#include <chrono>
#include <filesystem>
#include <fstream>
#include <future>
#include <iostream>
#include <random>
#include <string>
#include <vector>

using namespace ogdf;
namespace fs = std::filesystem;

/**
 * @brief Result data structure for algorithm execution
 */
struct Result {
	std::string graphType; // "BaAl" or "Regular"
	int n; // number of vertices
	int targetDensity; // target edges/vertices ratio
	int actualM; // actual number of edges after generation
	int instanceNum; // instance number (0-19)
	std::string algorithm;
	double runtimeSec;
	int deletedEdges;
	double subgraphDensity; // edges/vertices in resulting planar subgraph
	std::string status; // "success", "timeout", or error message
};

/**
 * @brief Generic algorithm runner with timing and verification
 */
template<typename TCost>
Result runAlgorithm(const Graph& G, const std::string& graphType, int targetDensity,
		int instanceNum, const std::string& algorithmName, PlanarSubgraphModule<TCost>& module) {
	Result result;
	result.graphType = graphType;
	result.n = G.numberOfNodes();
	result.targetDensity = targetDensity;
	result.actualM = G.numberOfEdges();
	result.instanceNum = instanceNum;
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
		int remainingEdges = result.actualM - result.deletedEdges;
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
 * @brief Run all algorithms on a graph in parallel (BM, BM+, C, C+, Ni)
 */
std::vector<Result> runAllAlgorithms(const Graph& G, const std::string& graphType,
		int targetDensity, int instanceNum) {
	std::vector<Result> results;

	// Launch all algorithms in parallel using std::async
	auto futureBM = std::async(std::launch::async, [&]() {
		PlanarSubgraphBoyerMyrvold bm;
		return runAlgorithm(G, graphType, targetDensity, instanceNum, "BM", bm);
	});

	auto futureBMPlus = std::async(std::launch::async, [&]() {
		PlanarSubgraphBoyerMyrvold bm;
		MaximalPlanarSubgraphSimple<int> bmPlus(bm);
		return runAlgorithm(G, graphType, targetDensity, instanceNum, "BM+", bmPlus);
	});

	auto futureC = std::async(std::launch::async, [&]() {
		PlanarSubgraphCactus<int> cactus;
		return runAlgorithm(G, graphType, targetDensity, instanceNum, "C", cactus);
	});

	auto futureCPlus = std::async(std::launch::async, [&]() {
		PlanarSubgraphCactus<int> cactus;
		MaximalPlanarSubgraphSimple<int> cPlus(cactus);
		return runAlgorithm(G, graphType, targetDensity, instanceNum, "C+", cPlus);
	});

	auto futureNi = std::async(std::launch::async, [&]() {
		MaximalPlanarSubgraphSimple<int> naive;
		return runAlgorithm(G, graphType, targetDensity, instanceNum, "Ni", naive);
	});

	// Collect results in order (BM, BM+, C, C+, Ni)
	results.push_back(futureBM.get());
	results.push_back(futureBMPlus.get());
	results.push_back(futureC.get());
	results.push_back(futureCPlus.get());
	results.push_back(futureNi.get());

	return results;
}

/**
 * @brief Generate a scale-free graph using Barabasi-Albert model
 *
 * @param G The graph to generate
 * @param n Number of nodes
 * @param targetDensity Target edges/vertices ratio
 * @return true if generation successful
 */
bool generateBarabasiAlbert(Graph& G, int n, int targetDensity) {
	G.clear();

	// Target number of edges
	int targetM = n * targetDensity;

	// For BA model: m_0 initial nodes, each new node adds m edges
	// Total edges after adding n nodes ≈ m * n (approximately)
	// We need to figure out m (minDegree parameter)

	// BA model: start with m_0 complete graph, then add (n - m_0) nodes
	// each connecting to m existing nodes
	// Total edges ≈ m_0*(m_0-1)/2 + m*(n-m_0)
	// For large n: edges ≈ m*n

	int minDegree = targetDensity;

	// Adjust for small cases
	if (minDegree < 1) {
		minDegree = 1;
	}

	try {
		preferentialAttachmentGraph(G, n, minDegree);

		// Make simple and connected
		makeSimpleUndirected(G);
		makeConnected(G);

		return true;
	} catch (const std::exception& e) {
		std::cerr << "Error generating BA graph: " << e.what() << std::endl;
		return false;
	}
}

/**
 * @brief Generate a random regular graph
 *
 * @param G The graph to generate
 * @param n Number of nodes
 * @param targetDensity Target edges/vertices ratio
 * @param maxAttempts Maximum attempts to generate valid graph
 * @return true if generation successful
 */
bool generateRandomRegular(Graph& G, int n, int targetDensity, int maxAttempts = 100) {
	G.clear();

	// For a d-regular graph: m = n*d/2
	// So if we want m = n*targetDensity, then d = 2*targetDensity
	int degree = 2 * targetDensity;

	// n*d must be even
	if ((n * degree) % 2 != 0) {
		degree++; // Make it even
	}

	// Degree must be less than n
	if (degree >= n) {
		degree = n - 1;
		if (degree % 2 != 0 && (n * degree) % 2 != 0) {
			degree--;
		}
	}

	if (degree < 2) {
		degree = 2;
	}

	// Try multiple times since randomRegularGraph may not terminate
	for (int attempt = 0; attempt < maxAttempts; attempt++) {
		try {
			randomRegularGraph(G, n, degree);

			// Make simple (just in case)
			makeSimpleUndirected(G);

			// Should already be connected for d >= 2, but verify
			if (!isConnected(G)) {
				makeConnected(G);
			}

			return true;
		} catch (const std::exception& e) {
			// Try again
			G.clear();
		}
	}

	std::cerr << "Failed to generate regular graph after " << maxAttempts << " attempts" << std::endl;
	return false;
}

/**
 * @brief Generate and test graphs for one configuration
 */
void processConfiguration(const std::string& graphType, int n, int targetDensity,
		int numInstances, std::vector<Result>& results) {

	std::cout << "Generating " << graphType << " graphs: n=" << n
			  << ", density=" << targetDensity << std::endl;

	for (int instance = 0; instance < numInstances; instance++) {
		Graph G;
		bool success = false;

		if (graphType == "BaAl") {
			success = generateBarabasiAlbert(G, n, targetDensity);
		} else if (graphType == "Regular") {
			success = generateRandomRegular(G, n, targetDensity);
		}

		if (!success || G.numberOfNodes() == 0) {
			std::cerr << "  Instance " << instance << ": Failed to generate graph" << std::endl;
			continue;
		}

		int actualN = G.numberOfNodes();
		int actualM = G.numberOfEdges();
		double actualDensity = static_cast<double>(actualM) / actualN;

		std::cout << "  Instance " << instance << ": n=" << actualN
				  << ", m=" << actualM << " (density=" << actualDensity << ")";

		// Check if planar
		if (isPlanar(G)) {
			std::cout << " [PLANAR - SKIPPED]" << std::endl;
			continue;
		}

		std::cout << " [NON-PLANAR]" << std::endl;

		// Run all algorithms
		auto algoResults = runAllAlgorithms(G, graphType, targetDensity, instance);
		for (const auto& result : algoResults) {
			results.push_back(result);
			std::cout << "    " << result.algorithm << ": "
					  << "t=" << result.runtimeSec << "s, "
					  << "del=" << result.deletedEdges << ", "
					  << "dens=" << result.subgraphDensity << " ["
					  << result.status << "]" << std::endl;
		}
	}

	std::cout << std::endl;
}

/**
 * @brief Write results to CSV file
 */
void writeResultsCSV(const std::vector<Result>& results, const std::string& outputPath) {
	std::ofstream out(outputPath);
	if (!out) {
		std::cerr << "Error: Could not open output file " << outputPath << std::endl;
		return;
	}

	// Write CSV header
	out << "graph_type,n,target_density,actual_m,instance_num,algorithm,"
		<< "runtime_sec,deleted_edges,subgraph_density,status\n";

	// Write data rows
	for (const auto& r : results) {
		out << r.graphType << ","
			<< r.n << ","
			<< r.targetDensity << ","
			<< r.actualM << ","
			<< r.instanceNum << ","
			<< r.algorithm << ","
			<< r.runtimeSec << ","
			<< r.deletedEdges << ","
			<< r.subgraphDensity << ","
			<< r.status << "\n";
	}

	out.close();
	std::cout << "Results written to: " << outputPath << std::endl;
}

/**
 * @brief Print summary statistics by algorithm and graph type
 */
void printSummary(const std::vector<Result>& results) {
	std::cout << "\n=== Summary by Graph Type and Algorithm ===" << std::endl;

	std::vector<std::string> graphTypes = {"BaAl", "Regular"};
	std::vector<std::string> algorithms = {"BM", "BM+", "C", "C+", "Ni"};

	for (const auto& graphType : graphTypes) {
		std::cout << "\n" << graphType << ":" << std::endl;

		for (const auto& algo : algorithms) {
			std::vector<Result> filtered;
			for (const auto& r : results) {
				if (r.graphType == graphType && r.algorithm == algo && r.status == "success") {
					filtered.push_back(r);
				}
			}

			if (filtered.empty()) {
				continue;
			}

			double totalTime = 0.0;
			double avgDensity = 0.0;

			for (const auto& r : filtered) {
				totalTime += r.runtimeSec;
				avgDensity += r.subgraphDensity;
			}

			std::cout << "  " << algo << ": "
					  << filtered.size() << " instances, "
					  << "avg_time=" << (totalTime / filtered.size()) << "s, "
					  << "avg_density=" << (avgDensity / filtered.size())
					  << std::endl;
		}
	}
}

/**
 * @brief Main function: Generate and test artificial graphs
 */
int main() {
	std::cout << "=== Phase 3: Artificial Graph Generation - Chimani et al. (2016) ===" << std::endl;
	std::cout << "Algorithms: BM, BM+, C, C+, Ni" << std::endl;
	std::cout << "Graph Types: BaAl (scale-free), Regular (random regular)" << std::endl;
	std::cout << std::endl;

	// Create results directory if it doesn't exist
	fs::create_directories("results");

	std::vector<Result> results;

	// Parameters from the paper
	std::vector<int> nodeCounts = {100, 1000, 10000};
	std::vector<int> densities = {2, 3, 5, 10, 20};
	int instancesPerConfig = 20;

	// Generate and test BaAl (scale-free) graphs
	std::cout << "========================================" << std::endl;
	std::cout << "BaAl (Barabasi-Albert Scale-Free Graphs)" << std::endl;
	std::cout << "========================================" << std::endl;
	for (int n : nodeCounts) {
		for (int density : densities) {
			processConfiguration("BaAl", n, density, instancesPerConfig, results);
		}
	}

	// Generate and test Regular graphs
	std::cout << "========================================" << std::endl;
	std::cout << "Regular (Random Regular Graphs)" << std::endl;
	std::cout << "========================================" << std::endl;
	for (int n : nodeCounts) {
		for (int density : densities) {
			processConfiguration("Regular", n, density, instancesPerConfig, results);
		}
	}

	// Print summary
	printSummary(results);

	// Write results to CSV
	writeResultsCSV(results, "results/phase3_results.csv");

	std::cout << "\nPhase 3 complete!" << std::endl;
	std::cout << "Total results: " << results.size() << std::endl;

	return 0;
}
