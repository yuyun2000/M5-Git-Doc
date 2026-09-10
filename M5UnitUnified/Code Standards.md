M5UnitUnified Code Standards

# Code Standards

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [.clang-format](.clang-format)
- [.github/ISSUE_TEMPLATE/bug-report.yml](.github/ISSUE_TEMPLATE/bug-report.yml)
- [.github/workflows/Arduino-Lint-Check.yml](.github/workflows/Arduino-Lint-Check.yml)
- [.github/workflows/clang-format-check.yml](.github/workflows/clang-format-check.yml)
- [.github/workflows/doxygen-gh-pages.yml](.github/workflows/doxygen-gh-pages.yml)

</details>



This document describes the coding standards and formatting rules enforced in the M5UnitUnified library. It covers the `.clang-format` configuration, automated enforcement through CI/CD, and local development workflows for maintaining consistent code style.

For information about the CI/CD workflows that enforce these standards, see [CI/CD Pipeline](#8.1). For guidance on submitting contributions that follow these standards, see [Contributing](#8.3).

---

## Overview

M5UnitUnified enforces strict code formatting standards using **clang-format version 13** with a customized Google-based style. All C++ source files (`.cpp`, `.hpp`, `.h`, `.c`, `.inl`, `.ino`) are automatically checked for formatting compliance on every push and pull request through GitHub Actions.

The formatting system covers:
- Source code in [src/]()
- Test code in [pio_project/test/]()
- Example sketches in [examples/Basic/]()

**Sources:** [.clang-format:1-168](), [.github/workflows/clang-format-check.yml:1-70]()

---

## Formatting Configuration

### Base Style and Layout

The configuration is based on the **Google C++ Style Guide** with significant customizations for embedded Arduino development. Key layout parameters:

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `BasedOnStyle` | `Google` | Foundation style guide |
| `ColumnLimit` | `120` | Maximum line length before wrapping |
| `IndentWidth` | `4` | Spaces per indentation level |
| `TabWidth` | `4` | Tab character display width |
| `UseTab` | `Never` | Always use spaces, never tabs |
| `PointerAlignment` | `Left` | `int* ptr` not `int *ptr` |

The 120-character column limit balances readability with practical screen space on modern displays, avoiding the overly restrictive 80-character limit while preventing excessively long lines.

**Sources:** [.clang-format:2-3](), [.clang-format:53](), [.clang-format:88](), [.clang-format:109](), [.clang-format:164-166]()

---

### Alignment and Spacing Rules

#### Consecutive Element Alignment

```cpp
// Enabled: AlignConsecutiveMacros and AlignConsecutiveAssignments
#define SHORT_NAME       1
#define VERY_LONG_NAME   2
#define MEDIUM_NAME      3

int shortVar       = 10;
int veryLongVar    = 20;
int anotherVar     = 30;
```

| Rule | Value | Effect |
|------|-------|--------|
| `AlignConsecutiveMacros` | `true` | Aligns `#define` values vertically |
| `AlignConsecutiveAssignments` | `true` | Aligns `=` operators in consecutive assignments |
| `AlignConsecutiveDeclarations` | `false` | Does not align variable names (too aggressive) |
| `AlignTrailingComments` | `true` | Aligns `//` comments at end of lines |

**Sources:** [.clang-format:6-8](), [.clang-format:11]()

#### Function and Template Formatting

| Rule | Value | Effect |
|------|-------|--------|
| `AlignAfterOpenBracket` | `Align` | Arguments align with opening bracket |
| `AllowAllParametersOfDeclarationOnNextLine` | `true` | Long parameter lists can wrap |
| `AlwaysBreakTemplateDeclarations` | `Yes` | Template parameters always on separate line |
| `BreakConstructorInitializers` | `BeforeColon` | Constructor initializer list breaks before `:` |

```cpp
// Template declaration formatting
template <typename T>
class Component {
    // Constructor initializer formatting
    Component(int a, int b, int c)
        : _param_a(a)
        , _param_b(b)
        , _param_c(c)
    {
    }
};
```

**Sources:** [.clang-format:5](), [.clang-format:14](), [.clang-format:24](), [.clang-format:50]()

---

### Brace Wrapping and Control Flow

The configuration uses **custom brace wrapping** with specific rules for different constructs:

| Construct | Wrapping | Example |
|-----------|----------|---------|
| Functions | `AfterFunction: true` | Brace on new line |
| Classes/Structs | `AfterClass: false` | Brace on same line |
| Control Statements | `AfterControlStatement: false` | Brace on same line |
| Namespaces | `AfterNamespace: false` | Brace on same line |

```cpp
// Function: brace on new line
void updateSensor()
{
    if (sensor.available()) {  // Control: brace on same line
        readData();
    }
}

// Class: brace on same line
class UnitCO2 : public Component {
public:
    bool begin() override;
};

// Namespace: brace on same line
namespace m5 { namespace unit {
    // ...
}}
```

**Sources:** [.clang-format:27-43](), [.clang-format:45]()

#### Short Statement Rules

| Rule | Value | Effect |
|------|-------|--------|
| `AllowShortBlocksOnASingleLine` | `Never` | Even `{}` must span lines |
| `AllowShortFunctionsOnASingleLine` | `false` | No single-line functions |
| `AllowShortIfStatementsOnASingleLine` | `WithoutElse` | `if (x) y;` allowed if no else |
| `AllowShortLoopsOnASingleLine` | `true` | `while (condition);` allowed |
| `AllowShortLambdasOnASingleLine` | `All` | Lambdas can be compact |

**Sources:** [.clang-format:15-20]()

---

### Include Directive Organization

The configuration defines a **4-tier include priority system** with automatic regrouping:

```cpp
// Priority 1: C standard headers
#include <stdint.h>
#include <string.h>

// Priority 2: C++ standard and external libraries
#include <algorithm>
#include <memory>
#include <M5Unified.h>

// Priority 3: Project headers
#include "M5UnitUnified.hpp"
#include "m5_unit_component.hpp"
```

| Priority | Pattern | Purpose |
|----------|---------|---------|
| 1 | `^<.*\.h>` | C standard headers |
| 2 | `^<.*` | C++ standard and system headers |
| 3 | `.*` | Project-local headers |

**Important:** `SortIncludes` is set to `false`, meaning include order is preserved as written. This is critical for Arduino headers that may have order dependencies.

**Sources:** [.clang-format:69-82](), [.clang-format:139]()

---

### Comment and Documentation

| Rule | Value | Effect |
|------|-------|--------|
| `ReflowComments` | `true` | Wraps comments to column limit |
| `SpacesBeforeTrailingComments` | `2` | Two spaces before `//` comments |
| `FixNamespaceComments` | `true` | Adds closing namespace comments |

```cpp
namespace m5 {
namespace unit {

class Component {
    int _value;  // Member variable comment
};

}  // namespace unit
}  // namespace m5
```

**Sources:** [.clang-format:64](), [.clang-format:138](), [.clang-format:152]()

---

## CI Enforcement Workflow

### Automated Formatting Checks

The [clang-format-check.yml](.github/workflows/clang-format-check.yml:1-70)() workflow runs on:
- **Every push** to any branch (except release tags)
- **Every pull request**
- **Manual triggers** via `workflow_dispatch`

Changes to the following file types trigger the workflow:

```yaml
paths:
  - '**.ino'
  - '**.cpp'
  - '**.hpp'
  - '**.h'
  - '**.c'
  - '**.inl'
```

**Sources:** [.github/workflows/clang-format-check.yml:6-32]()

### Check Matrix

The workflow checks three distinct code areas in parallel:

| Matrix Path | Check Directory | Purpose |
|-------------|----------------|---------|
| `src` | [src/]() | Main library source code |
| `pio_project/test` | [pio_project/test/]() | GoogleTest unit tests |
| `examples/Basic` | [examples/Basic/]() | Example Arduino sketches |

Each path is checked independently using `jidicula/clang-format-action@v4.10.2` with **clang-format version 13**.

**Sources:** [.github/workflows/clang-format-check.yml:42-68]()

### File Inclusion Pattern

The workflow uses a comprehensive regex pattern to match C/C++ source files:

```yaml
INCLUDE_REGEX: ^.*\.((((c|C)(c|pp|xx|\+\+)?$)|((h|H)h?(pp|xx|\+\+)?$))|(inl|ino|pde|proto|cu))$
```

This matches:
- C/C++ source: `.c`, `.cc`, `.cpp`, `.cxx`, `.c++`, `.C`, `.CC`, `.CPP`, `.CXX`, `.C++`
- C/C++ headers: `.h`, `.hh`, `.hpp`, `.hxx`, `.h++`, `.H`, `.HH`, `.HPP`, `.HXX`, `.H++`
- Arduino: `.ino`, `.pde`
- Special: `.inl` (inline), `.proto` (protocol buffers), `.cu` (CUDA)

**Sources:** [.github/workflows/clang-format-check.yml:3-4]()

---

## Formatting Enforcement Pipeline

```mermaid
flowchart TD
    subgraph "Developer Workflow"
        DEV["Developer<br/>Writes Code"]
        COMMIT["git commit"]
        PUSH["git push"]
    end
    
    subgraph "GitHub Actions Trigger"
        TRIGGER["Workflow Trigger<br/>clang-format-check.yml"]
        FILTER["Path Filter<br/>**.cpp, **.hpp, etc"]
        MATRIX["Matrix Strategy<br/>3 parallel jobs"]
    end
    
    subgraph "Parallel Check Jobs"
        JOB1["Job: src/<br/>━━━━━━━━━<br/>Main library code"]
        JOB2["Job: test/<br/>━━━━━━━━━<br/>GoogleTest suites"]
        JOB3["Job: examples/<br/>━━━━━━━━━<br/>Arduino sketches"]
    end
    
    subgraph "Formatting Validation"
        CHECKOUT["actions/checkout@v4<br/>Pull request HEAD"]
        CLANG["jidicula/clang-format-action@v4.10.2<br/>━━━━━━━━━━━━━━━━━━━<br/>clang-format version 13<br/>include-regex matching"]
        COMPARE["Compare<br/>formatted vs original"]
    end
    
    subgraph "Results"
        PASS["✓ All checks pass<br/>PR can merge"]
        FAIL["✗ Formatting errors<br/>━━━━━━━━━━━━━<br/>Shows diff output<br/>Blocks merge"]
    end
    
    DEV --> COMMIT
    COMMIT --> PUSH
    PUSH --> TRIGGER
    TRIGGER --> FILTER
    FILTER -->|"Files match pattern"| MATRIX
    
    MATRIX --> JOB1
    MATRIX --> JOB2
    MATRIX --> JOB3
    
    JOB1 --> CHECKOUT
    JOB2 --> CHECKOUT
    JOB3 --> CHECKOUT
    
    CHECKOUT --> CLANG
    CLANG --> COMPARE
    
    COMPARE -->|"No differences"| PASS
    COMPARE -->|"Differences found"| FAIL
    
    FAIL -.->|"Developer must"| FIX["Run clang-format locally<br/>Commit formatting fixes<br/>Push again"]
    FIX -.-> PUSH
```

**Diagram: Automated Formatting Enforcement Flow**

The workflow uses **concurrency control** to cancel in-progress checks when new commits are pushed to the same branch, preventing redundant validation of superseded code.

**Sources:** [.github/workflows/clang-format-check.yml:38-68]()

---

## Local Development Workflow

### Installing clang-format

Developers should install **clang-format version 13** locally to format code before committing:

```bash
# Ubuntu/Debian
sudo apt-get install clang-format-13

# macOS
brew install clang-format

# Verify version
clang-format --version  # Should be 13.x.x
```

### Formatting Commands

```bash
# Format a single file in-place
clang-format -i src/m5_unit_component.hpp

# Format all C++ files in a directory
find src/ -name '*.cpp' -o -name '*.hpp' | xargs clang-format -i

# Check formatting without modifying (dry-run)
clang-format --dry-run --Werror src/m5_unit_component.hpp

# Show diff of what would change
clang-format src/m5_unit_component.hpp | diff -u src/m5_unit_component.hpp -
```

### IDE Integration

Most modern IDEs support automatic clang-format integration:

**Visual Studio Code:**
```json
{
    "C_Cpp.clang_format_style": "file",
    "C_Cpp.clang_format_path": "/usr/bin/clang-format-13",
    "editor.formatOnSave": true
}
```

**CLion/IntelliJ:**
- Settings → Editor → Code Style → C/C++
- Set scheme to "ClangFormat"
- Enable "Enable ClangFormat"

The IDE will automatically detect and use [.clang-format](.clang-format:1-168)() from the repository root.

---

## Configuration Application Hierarchy

```mermaid
graph TB
    subgraph "Repository Structure"
        ROOT[".clang-format<br/>━━━━━━━━━━━━━<br/>Google base + customizations<br/>120 column limit<br/>4-space indent"]
        
        SRC["src/<br/>━━━━━━━━━━━━━<br/>M5UnitUnified.hpp<br/>m5_unit_component.hpp<br/>m5_unit_unified.hpp<br/>adapter/"]
        
        TEST["pio_project/test/<br/>━━━━━━━━━━━━━<br/>unit_googletest.cpp<br/>component/*.cpp<br/>adapter/*.cpp"]
        
        EXAMPLES["examples/Basic/<br/>━━━━━━━━━━━━━<br/>Simple/*.ino<br/>ComponentOnly/*.ino<br/>SelfUpdate/*.ino"]
    end
    
    subgraph "CI Workflow Matrix"
        WORKFLOW["clang-format-check.yml<br/>━━━━━━━━━━━━━━━━━<br/>Strategy: matrix.path"]
        
        CHECK1["Matrix Job 1<br/>━━━━━━━━━━━━━<br/>check-path: src<br/>exclude-regex: none"]
        
        CHECK2["Matrix Job 2<br/>━━━━━━━━━━━━━<br/>check-path: pio_project/test<br/>exclude-regex: none"]
        
        CHECK3["Matrix Job 3<br/>━━━━━━━━━━━━━<br/>check-path: examples/Basic<br/>exclude-regex: none"]
    end
    
    subgraph "Formatting Engine"
        ENGINE["clang-format v13<br/>━━━━━━━━━━━━━━━━━<br/>jidicula/clang-format-action"]
        
        REGEX["INCLUDE_REGEX<br/>━━━━━━━━━━━━━━━━━<br/>Matches: .cpp .hpp .h .c .inl .ino"]
        
        CONFIG_LOAD["Load .clang-format<br/>from repository root"]
    end
    
    subgraph "File Processing"
        CPP_FILES["C++ Source Files<br/>━━━━━━━━━━━━━━━━━<br/>*.cpp, *.hpp, *.h"]
        
        INO_FILES["Arduino Sketches<br/>━━━━━━━━━━━━━━━━━<br/>*.ino"]
        
        TEST_FILES["Test Source<br/>━━━━━━━━━━━━━━━━━<br/>GoogleTest suites"]
    end
    
    subgraph "Validation Result"
        DIFF["Format Diff Check<br/>━━━━━━━━━━━━━━━━━<br/>Compare original vs formatted"]
        
        PASS["✓ No Changes<br/>Code follows standards"]
        
        FAIL["✗ Differences Found<br/>━━━━━━━━━━━━━━━━━<br/>Shows formatting diff<br/>CI check fails"]
    end
    
    ROOT --> SRC
    ROOT --> TEST
    ROOT --> EXAMPLES
    
    SRC --> CPP_FILES
    TEST --> TEST_FILES
    EXAMPLES --> INO_FILES
    
    WORKFLOW --> CHECK1
    WORKFLOW --> CHECK2
    WORKFLOW --> CHECK3
    
    CHECK1 --> ENGINE
    CHECK2 --> ENGINE
    CHECK3 --> ENGINE
    
    ENGINE --> REGEX
    ENGINE --> CONFIG_LOAD
    
    CONFIG_LOAD --> ROOT
    
    REGEX --> CPP_FILES
    REGEX --> TEST_FILES
    REGEX --> INO_FILES
    
    CPP_FILES --> DIFF
    TEST_FILES --> DIFF
    INO_FILES --> DIFF
    
    DIFF -->|"No changes needed"| PASS
    DIFF -->|"Formatting required"| FAIL
```

**Diagram: Configuration Hierarchy and Application Flow**

The [.clang-format](.clang-format:1-168)() configuration file at the repository root is automatically discovered by clang-format when processing any file in the repository tree. The CI workflow matrix ensures comprehensive coverage across all code areas while maintaining consistent formatting rules.

**Sources:** [.clang-format:1-168](), [.github/workflows/clang-format-check.yml:42-68]()

---

## Special Configuration Notes

### Disabled Sorting

Two sorting features are **intentionally disabled**:

```yaml
SortIncludes: false  # Preserve include order
SortUsingDeclarations: true  # But sort using declarations
```

**Rationale:** Arduino libraries often have order-dependent includes (e.g., `Arduino.h` must come before certain platform headers). Manual include ordering is preserved to prevent build breakage. However, `using` declarations within a scope are sorted for consistency.

**Sources:** [.clang-format:139-140]()

### Macro Definitions

The configuration recognizes common Qt and Boost macros but does not define Arduino-specific macros like `PROGMEM` or `IRAM_ATTR`. These are typically handled correctly without special declaration.

```yaml
StatementMacros:
  - Q_UNUSED
  - QT_REQUIRE_VERSION
ForEachMacros:
  - foreach
  - Q_FOREACH
  - BOOST_FOREACH
```

**Sources:** [.clang-format:65-68](), [.clang-format:161-163]()

### Penalty Tuning

The configuration uses **penalty values** to guide line-breaking decisions:

| Penalty | Value | Effect |
|---------|-------|--------|
| `PenaltyBreakString` | `1000` | Strongly avoid breaking strings |
| `PenaltyExcessCharacter` | `1000000` | Extremely avoid exceeding column limit |
| `PenaltyBreakComment` | `300` | Moderately avoid breaking comments |
| `PenaltyReturnTypeOnItsOwnLine` | `200` | Prefer keeping return type with function |

These values create a hierarchy of formatting preferences when clang-format must decide where to insert line breaks.

**Sources:** [.clang-format:101-108]()

---

## Additional CI Standards

### Arduino Library Linting

Beyond code formatting, the [Arduino-Lint-Check.yml](.github/workflows/Arduino-Lint-Check.yml:1-28)() workflow validates Arduino library structure:

- Library metadata (`library.properties`)
- Directory structure compliance
- Example sketch validity
- Keyword definitions (`keywords.txt`)

This runs with **strict compliance** mode on all pushes and pull requests to main/master branches.

**Sources:** [.github/workflows/Arduino-Lint-Check.yml:1-28]()

### Documentation Standards

The [doxygen-gh-pages.yml](.github/workflows/doxygen-gh-pages.yml:1-27)() workflow generates API documentation using **Doxygen 1.11.0** and deploys it to GitHub Pages on each release. Code comments should follow Doxygen conventions:

```cpp
/**
 * @brief Update sensor readings
 * @return true if new data available, false otherwise
 */
bool update() override;
```

**Sources:** [.github/workflows/doxygen-gh-pages.yml:1-27]()

---

## Summary

The M5UnitUnified code standards system provides:

1. **Consistent Style**: Google-based C++ style with embedded-friendly customizations (120-column, 4-space indent)
2. **Automated Enforcement**: GitHub Actions checks on every commit across three code areas
3. **Developer-Friendly**: Local clang-format integration with IDE support
4. **Arduino-Aware**: Include ordering preservation and Arduino file type support
5. **Comprehensive Coverage**: Source, tests, and examples all follow the same standards

Developers must ensure their code passes clang-format checks before pull requests can be merged. Running `clang-format -i` locally before committing prevents CI failures and speeds up the review process.

**Sources:** [.clang-format:1-168](), [.github/workflows/clang-format-check.yml:1-70]()
