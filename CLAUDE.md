# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

OGDF (Open Graph Drawing Framework / Open Graph algorithms and Data structures Framework) is a self-contained C++ library for graph algorithms and automatic graph drawing. It requires C++17 with `std::filesystem` support. Our goal is NOT to add new features, but to do a replication study of the paper Chimani et al. (2016) which is stored in `papers/chimani2016_maximal_planar_subgraph.md` .

## Build System

OGDF uses CMake (3.10+) as its meta-build system. The project supports both in-source and out-of-source builds, with out-of-source builds strongly recommended.

### Basic Build Commands

```bash
# Out-of-source build (recommended)
mkdir build && cd build
cmake ..
make -j8  # parallel build with 8 jobs

# In-source build
cmake .
make -j8
```

### Important Build Targets

- `make` (default): Builds OGDF library and COIN dependency
- `make tests`: Builds all tests
- `make examples`: Builds all example programs
- `make build-all`: Builds OGDF, tests, and examples
- `make doc`: Builds Doxygen documentation (in-source)

### Build Configuration

Use `ccmake` for interactive configuration. Key CMake options:

- `CMAKE_BUILD_TYPE`: `Release` (default) or `Debug`
- `OGDF_DEBUG_MODE`: `REGULAR` (default), `HEAVY`, or `NONE` - controls assertion level
- `OGDF_MEMORY_MANAGER`: `POOL_TS` (default), `POOL_NTS`, or `MALLOC_TS`
- `OGDF_USE_ASSERT_EXCEPTIONS`: `OFF` (default) or `ON` - throw exceptions on failed assertions
- `OGDF_SEPARATE_TESTS`: `OFF` (default) or `ON` - build separate test executables (useful for development)
- `OGDF_WARNING_ERRORS`: `OFF` (default) or `ON` - treat warnings as errors
- `COIN_SOLVER`: `CLP` (default), `GRB`, etc. - linear program solver to use
- `OGDF_INCLUDE_CGAL`: `OFF` (default) - enable CGAL-dependent components

If compilation fails with `-Werror` or `C2220`, disable warning-as-error mode:
```bash
cmake -DOGDF_WARNING_ERRORS=OFF .
```

## Testing

Tests use the [Bandit](https://banditcpp.github.io/bandit/) framework and are located in `test/src/`.

### Running Tests

```bash
# Build all tests
make tests

# Run all tests (if OGDF_SEPARATE_TESTS=OFF, default)
./tests

# Run specific test (if OGDF_SEPARATE_TESTS=ON)
./test/bin/test-<name>
```

### Adding New Tests

1. Create a new `.cpp` file in the appropriate subdirectory of `test/src/`
2. Name it `your-class-name.cpp` or `your-class-category.cpp`
3. Write Bandit test code
4. CMake will automatically discover and compile it
5. For test development, set `OGDF_SEPARATE_TESTS=ON` in CMake configuration

## Code Architecture

### Directory Structure

- `include/ogdf/`: Header files organized by module
- `src/ogdf/`: Implementation files, mirroring the include structure
- `test/`: Test framework and test files
- `doc/`: Documentation, including code examples
- `cmake/`: CMake configuration modules
- `util/`: Utility scripts

### Core Modules

OGDF is organized into modules that correspond to directories in `include/ogdf/` and `src/ogdf/`:

- `basic/`: Core graph data structures (Graph, nodes, edges, adjacency), graph attributes, arrays, memory management
- `graphalg/`: General graph algorithms (shortest paths, connectivity, spanning trees, etc.)
- `planarity/`: Planarity testing and planar embedding algorithms
- `energybased/`: Force-directed and energy-based layout algorithms
- `layered/`: Hierarchical/layered graph drawing (Sugiyama framework)
- `orthogonal/`: Orthogonal graph drawing algorithms
- `tree/`: Tree layout algorithms
- `planarlayout/`: Layout algorithms for planar graphs
- `cluster/`: Clustered graph data structures and algorithms
- `augmentation/`: Graph augmentation algorithms
- `decomposition/`: Graph decomposition algorithms (triconnectivity, etc.)
- `fileformats/`: Graph file I/O (GML, GraphML, DOT, etc.)
- `geometric/`: Geometric algorithms (requires CGAL if enabled)
- `lpsolver/`: Linear programming solver interface (COIN-OR integration)
- `lib/`: External libraries (COIN-OR, Minisat, Abacus, etc.)

### Key Concepts

**Graph representation**: OGDF uses a custom graph data structure with explicit node, edge, and adjacency entry objects. The main classes are:
- `Graph`: The core graph class
- `node`, `edge`, `adjEntry`: Handle types for graph elements
- `NodeArray<T>`, `EdgeArray<T>`, `AdjEntryArray<T>`: Efficient attribute storage indexed by graph elements
- `GraphAttributes`: Container for common graph attributes (coordinates, labels, colors, etc.)
- `GraphCopy`: Extended graph that maintains a mapping to an original graph
- `CombinatorialEmbedding`: Represents a planar embedding with faces

**Memory management**: OGDF has custom memory managers (configured via `OGDF_MEMORY_MANAGER`) for performance. Code uses standard `new`/`delete` but may be routed through custom allocators.

**Assertions**: OGDF uses extensive assertions via custom macros (`OGDF_ASSERT`, `OGDF_HEAVY_ASSERT`). These are only active in debug mode depending on `OGDF_DEBUG_MODE` setting.

**Namespace**: All OGDF code is in the `ogdf` namespace.

## Coding Standards

### File Organization

- Header files (`.h`) go in `include/ogdf/<subdir>/`
- Source files (`.cpp`) go in `src/ogdf/<subdir>/`
- File name should match the main class name (e.g., `MyClass` → `MyClass.h` and `MyClass.cpp`)
- Use templates from `doc/template.h` and `doc/template.cpp` for new files

### Style Conventions

**Code formatting**: The project uses clang-format (v15+) with configuration in `.clang-format`. Run clang-format on all modified files before committing.

Key style points:
- Use tabs for indentation (TabWidth=4), spaces for alignment
- CamelCase for variable names
- Prefix member variables with `m_` (e.g., `m_nodeCount`)
- Use American English for all code, comments, and documentation
- Column limit: 100 characters
- Attach braces (K&R style): `if (condition) {`
- Use `enum class`, not unscoped enums
- Use `using` instead of `typedef`
- Macro names: `OGDF_ALL_CAPS_WITH_UNDERSCORES` (must prefix with `OGDF_` in headers)
- No double underscores in macro names

**Best practices**:
- Follow DRY (Don't Repeat Yourself) and SOLID principles
- Write self-documenting code with descriptive names
- Use Doxygen documentation for all public interfaces
- Write unit tests for new classes (preferably before implementation)
- Don't comment out code; use `#if 0` ... `#endif` if necessary
- Avoid "clever" optimizations; trust the compiler

### Documentation

Use Doxygen for documentation. Every public member must have at least a brief comment. Document parameters if not self-explanatory or if only certain values are valid.

Example:
```cpp
/**
 * Returns whether \p e is a bridge.
 *
 * An edge is a bridge iff removing it increases the number of components.
 *
 * @param G the graph containing \p e
 * @param e the edge to be tested
 * @return \c true iff \p e is a bridge of \p G
 */
bool isBridge(const Graph& G, edge e);
```

## Version Control

### Branch Naming

Use lowercase characters, numbers, and `-` only. Format: `<username>-[issue-<number>-]<description>`

Examples:
- `peter-deprecated`
- `peter-issue-38-deprecated`

### Commit Messages

- Use present tense for changes: "Add Foo" not "Added Foo"
- First line is a title/summary (max 80 chars)
- Can add blank line + detailed description below
- Make logical commits (one per feature/fix)

### Merging

Minimum 24 hours between proposing a merge request and accepting it. Review phase extends if major changes are introduced.

## Building User Code Against OGDF

### With CMake (recommended)

```cmake
find_package(OGDF REQUIRED)
add_executable(my-exe main.cpp)
target_link_libraries(my-exe OGDF)
```

If OGDF is not installed globally, pass `-DOGDF_DIR=<OGDF build directory>` when running cmake.

### Manual Linking

Include paths:
- `<OGDF build dir>/include/ogdf-{release,debug}`
- `<OGDF source dir>/include`

Link against: `-lOGDF -lCOIN`

**Important**: OGDF and user code must be compiled in the same mode (Debug vs Release) to avoid crashes. Use `examples/special/check-build-mode.cpp` to verify configuration.

## Additional Resources

- Reference Documentation: https://ogdf.github.io/doc/ogdf/
- Build Guide: `doc/build.md`
- Coding Standards: `doc/standards.md`
- Compiler Defines: `doc/defines.md`
- Workflow Guide: `doc/workflow.md`
- Developer's Guide: `doc/dev-guide.md`
