M5UnitUnified Development Guide

# Development Guide

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [.clang-format](.clang-format)
- [.github/ISSUE_TEMPLATE/bug-report.yml](.github/ISSUE_TEMPLATE/bug-report.yml)
- [.github/workflows/Arduino-Lint-Check.yml](.github/workflows/Arduino-Lint-Check.yml)
- [.github/workflows/clang-format-check.yml](.github/workflows/clang-format-check.yml)
- [.github/workflows/doxygen-gh-pages.yml](.github/workflows/doxygen-gh-pages.yml)

</details>



This document provides guidance for developers contributing to the M5UnitUnified library, including local development setup, code quality standards, and continuous integration workflows. It serves as an entry point for understanding the development process and maintaining code consistency.

For detailed CI/CD pipeline documentation, see [CI/CD Pipeline](#8.1). For specific code formatting rules, see [Code Standards](#8.2). For contribution procedures and templates, see [Contributing](#8.3).

---

## Development Workflow Overview

The M5UnitUnified project follows a standard GitHub-based development workflow with automated quality checks enforced through GitHub Actions. All code contributions must pass formatting validation, Arduino library compliance checks, and build verification before merging.

```mermaid
graph TD
    Fork["Fork Repository<br/>github.com/m5stack/M5UnitUnified"]
    Clone["Local Clone<br/>git clone"]
    Branch["Create Branch<br/>git checkout -b feature/xxx"]
    
    Dev["Local Development"]
    Format["Format Code<br/>clang-format"]
    Test["Test Locally<br/>pio test"]
    Commit["Commit Changes<br/>git commit"]
    
    Push["Push Branch<br/>git push origin"]
    PR["Create Pull Request"]
    
    subgraph "Automated CI Checks"
        ClangCheck["clang-format-check.yml<br/>Validates Code Style"]
        LintCheck["Arduino-Lint-Check.yml<br/>Library Compliance"]
        BuildCheck["Build Verification<br/>45 Environments"]
    end
    
    Review["Code Review<br/>Maintainer Approval"]
    Merge["Merge to Main"]
    
    Release["Release Event"]
    Doxygen["doxygen-gh-pages.yml<br/>Deploy Documentation"]
    
    Fork --> Clone
    Clone --> Branch
    Branch --> Dev
    
    Dev --> Format
    Format --> Test
    Test --> Commit
    Commit --> Dev
    
    Commit --> Push
    Push --> PR
    
    PR --> ClangCheck
    PR --> LintCheck
    PR --> BuildCheck
    
    ClangCheck --> Review
    LintCheck --> Review
    BuildCheck --> Review
    
    Review --> Merge
    Merge --> Release
    Release --> Doxygen
    
    Review -.fails.-> Dev
```

**CI Workflow Triggers**:
- `clang-format-check.yml` triggers on push/PR when C/C++ files change
- `Arduino-Lint-Check.yml` triggers on push/PR to master/main branches
- `doxygen-gh-pages.yml` triggers on release events or manual dispatch

Sources: [.github/workflows/clang-format-check.yml:1-70](), [.github/workflows/Arduino-Lint-Check.yml:1-28](), [.github/workflows/doxygen-gh-pages.yml:1-27]()

---

## Local Development Environment Setup

### Required Tools

| Tool | Purpose | Minimum Version |
|------|---------|-----------------|
| **PlatformIO** | Build system, dependency management | Latest stable |
| **clang-format** | Code formatting | Version 13 |
| **Git** | Version control | 2.x |
| **Python** | PlatformIO backend | 3.7+ |

### PlatformIO Configuration

The repository includes a complete PlatformIO configuration at `platformio.ini` supporting 14 M5Stack boards across 45 build environments. Developers should use PlatformIO for local builds and testing.

```bash
# Install PlatformIO
pip install platformio

# Build specific example for a board
pio run -e m5stack-cores3_simple

# Run tests (if implemented)
pio test -e m5stack-cores3_simple

# Clean build artifacts
pio run --target clean
```

For the complete build matrix, see [Example Build Matrix](#6.4).

### Code Formatting Setup

Install clang-format version 13 to match CI requirements:

```bash
# Ubuntu/Debian
apt install clang-format-13

# macOS
brew install clang-format@13

# Verify version
clang-format --version
```

Format code before committing:

```bash
# Format all C/C++ files in src/
clang-format -i src/**/*.{cpp,hpp,h,c}

# Format test files
clang-format -i pio_project/test/**/*.{cpp,hpp}

# Format examples
clang-format -i examples/**/*.{cpp,ino}
```

The `.clang-format` configuration enforces Google style with project-specific modifications. See [Code Standards](#8.2) for details.

Sources: [.github/workflows/clang-format-check.yml:63-68](), [.clang-format:1-5]()

---

## Continuous Integration Architecture

```mermaid
graph LR
    subgraph "GitHub Events"
        Push["Push Event<br/>tags-ignore: *.*.*, v*.*.*<br/>branches: *"]
        PR["Pull Request Event<br/>any branch"]
        Release["Release Event"]
        Manual["workflow_dispatch<br/>Manual Trigger"]
    end
    
    subgraph "Workflow: clang-format-check.yml"
        FormatJob["Job: formatting-check<br/>runs-on: ubuntu-latest"]
        
        subgraph "Matrix Strategy"
            PathSrc["path: src<br/>exclude: ''"]
            PathTest["path: pio_project/test<br/>exclude: ''"]
            PathExamples["path: examples/Basic<br/>exclude: ''"]
        end
        
        FormatAction["Action: jidicula/clang-format-action@v4.10.2<br/>clang-format-version: 13<br/>include-regex: INCLUDE_REGEX"]
    end
    
    subgraph "Workflow: Arduino-Lint-Check.yml"
        LintJob["Job: lint<br/>runs-on: ubuntu-latest"]
        LintAction["Action: arduino/arduino-lint-action@v2<br/>library-manager: update<br/>compliance: strict"]
    end
    
    subgraph "Workflow: doxygen-gh-pages.yml"
        DoxygenJob["Job: deploy<br/>runs-on: ubuntu-latest"]
        DoxygenAction["Action: m5stack/M5Utility/.github/actions/doxygen@develop<br/>doxygen_version: 1.11.0<br/>branch: gh-pages<br/>folder: docs/html"]
    end
    
    Push --> FormatJob
    PR --> FormatJob
    Push --> LintJob
    PR --> LintJob
    Release --> DoxygenJob
    Manual --> DoxygenJob
    
    FormatJob --> PathSrc
    FormatJob --> PathTest
    FormatJob --> PathExamples
    
    PathSrc --> FormatAction
    PathTest --> FormatAction
    PathExamples --> FormatAction
    
    LintJob --> LintAction
    DoxygenJob --> DoxygenAction
```

**Concurrency Control**: All workflows use `github.workflow` and `github.ref` for concurrency grouping with `cancel-in-progress: true`, preventing redundant builds when pushing multiple commits rapidly.

**File Path Filtering**: The clang-format workflow only triggers when files matching patterns `**.{ino,cpp,hpp,h,c,inl}` are modified, reducing unnecessary CI runs.

Sources: [.github/workflows/clang-format-check.yml:38-68](), [.github/workflows/Arduino-Lint-Check.yml:13-27](), [.github/workflows/doxygen-gh-pages.yml:11-26]()

---

## Code Organization for New Units

When adding a new unit to M5UnitUnified, follow this structure:

### Directory Layout

```
lib/
└── M5Unit-{NAME}/
    ├── M5Unit{NAME}.hpp          # Public header
    ├── M5Unit{NAME}.cpp          # Implementation
    └── unit/
        └── unit_{NAME}.hpp        # Internal header (if needed)

examples/
└── Unit{NAME}/
    ├── Simple/
    │   └── Simple.ino
    ├── SelfUpdate/
    │   └── SelfUpdate.ino
    └── ComponentOnly/
        └── ComponentOnly.ino

pio_project/test/
└── embedded/
    └── test_unit_{name}/
        └── test_unit_{name}.cpp
```

### Header Structure

New unit headers should follow this pattern:

```cpp
// M5Unit{NAME}.hpp
#ifndef M5_UNIT_COMPONENT_{NAME}_HPP
#define M5_UNIT_COMPONENT_{NAME}_HPP

#include <M5UnitUnified.hpp>
#include <M5Utility.h>
// Protocol-specific includes
#include <Wire.h>  // For I2C units

namespace m5 {
namespace unit {

class Unit{NAME} : public Component {
    M5_UNIT_COMPONENT_HPP_BUILDER(Unit{NAME}, 0x{ADDR});
    
public:
    // Configuration structure
    struct config_t {
        // Unit-specific configuration
    };
    
    explicit Unit{NAME}(uint8_t addr = DEFAULT_ADDRESS);
    virtual ~Unit{NAME}() {}
    
    virtual bool begin() override;
    virtual void update(const bool force = false) override;
    
    // Unit-specific public methods
    
protected:
    M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER();
    
    // Unit-specific protected members
};

}  // namespace unit
}  // namespace m5
#endif
```

Key patterns to follow:
- Use `M5_UNIT_COMPONENT_HPP_BUILDER` macro for common component boilerplate
- Implement `begin()` for initialization and hardware detection
- Implement `update()` for periodic data acquisition
- Use `M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER` for periodic sensor units

For builder macro details, see [Builder Macros](#10.4).

---

## Quality Assurance Checklist

Before submitting a pull request, ensure:

### Code Quality

- [ ] Code formatted with `clang-format` version 13
- [ ] No compiler warnings with `-Wall -Wextra -Werror` flags
- [ ] Follows naming conventions (PascalCase for classes, snake_case for members)
- [ ] Header guards use format `M5_UNIT_COMPONENT_{NAME}_HPP`
- [ ] Includes are organized (system headers, then project headers)

### Documentation

- [ ] Public methods have Doxygen comments with `@brief`, `@param`, `@return`
- [ ] Complex algorithms have inline comments
- [ ] Examples demonstrate all key functionality
- [ ] README.md updated if adding new features

### Testing

- [ ] Builds successfully on at least one M5Stack board
- [ ] Example sketches compile and run
- [ ] Hardware tested if possible (document setup in PR)
- [ ] Unit tests added for testable logic

### Arduino Library Compliance

The Arduino Lint action enforces strict compliance:
- Valid `library.properties` format
- Correct version numbering (semantic versioning)
- Proper `keywords.txt` syntax
- License file present

Sources: [.github/workflows/Arduino-Lint-Check.yml:23-27](), [.github/workflows/clang-format-check.yml:4-5]()

---

## Issue and Pull Request Templates

### Bug Report Template

The repository provides a structured bug report template to ensure consistent issue reporting:

```mermaid
graph TD
    BugForm["bug-report.yml<br/>GitHub Issue Form"]
    
    Sections["Required Sections"]
    
    Desc["description<br/>Clear bug description<br/>Required: true"]
    Repro["reproduce<br/>Step-by-step instructions<br/>Required: true"]
    Expected["expected<br/>Expected behavior<br/>Required: true"]
    
    Optional["Optional Sections"]
    
    Screenshots["screenshots<br/>Visual aids"]
    Env["information<br/>OS, IDE, version"]
    Additional["additional<br/>Extra context"]
    
    Checklist["Issue Checklist"]
    
    SearchCheck["Searched previous issues<br/>Required: true"]
    DetailsCheck["Contains necessary details<br/>Required: true"]
    
    BugForm --> Sections
    BugForm --> Optional
    BugForm --> Checklist
    
    Sections --> Desc
    Sections --> Repro
    Sections --> Expected
    
    Optional --> Screenshots
    Optional --> Env
    Optional --> Additional
    
    Checklist --> SearchCheck
    Checklist --> DetailsCheck
```

**Community Guidance**: The template directs troubleshooting questions to the M5Stack community forum at https://community.m5stack.com rather than GitHub issues, reserving issues for verified defects.

**Label Assignment**: Bug reports automatically receive `type: bug` label for triage.

Sources: [.github/ISSUE_TEMPLATE/bug-report.yml:1-83]()

---

## clang-format Configuration Overview

The `.clang-format` file defines code style rules enforced by CI. Key configurations:

| Setting | Value | Purpose |
|---------|-------|---------|
| `BasedOnStyle` | Google | Foundation style guide |
| `ColumnLimit` | 120 | Maximum line length |
| `IndentWidth` | 4 | Spaces per indentation level |
| `PointerAlignment` | Left | `int* ptr` not `int *ptr` |
| `BreakBeforeBraces` | Custom | Function braces on new line |
| `AlignConsecutiveAssignments` | true | Align `=` in consecutive lines |
| `AlignConsecutiveMacros` | true | Align macro definitions |
| `SortIncludes` | false | Preserve manual include order |

**Critical for Consistency**: The CI uses clang-format version 13 specifically. Other versions may produce different formatting results, causing CI failures.

**File Coverage**: The CI checks three paths with separate matrix entries:
1. `src/` - Core library implementation
2. `pio_project/test/` - Test code
3. `examples/Basic/` - Example sketches

**Include Regex**: Files matched by `^.*\.((((c|C)(c|pp|xx|\+\+)?$)|((h|H)h?(pp|xx|\+\+)?$))|(inl|ino|pde|proto|cu))$` are validated.

Sources: [.clang-format:1-167](), [.github/workflows/clang-format-check.yml:4-68]()

---

## Documentation Generation

Documentation is automatically generated and deployed via the Doxygen workflow:

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant GH as GitHub
    participant WF as doxygen-gh-pages.yml
    participant Action as M5Utility/doxygen@develop
    participant Pages as gh-pages Branch
    
    Dev->>GH: Create Release
    GH->>WF: Trigger workflow
    WF->>Action: Run doxygen action
    
    Note over Action: Clone repository
    Note over Action: Install Doxygen 1.11.0
    
    Action->>Action: Run doxygen with docs/Doxyfile
    
    Note over Action: Generate HTML in docs/html/
    
    Action->>Pages: Commit and push to gh-pages
    Pages->>GH: Deploy to GitHub Pages
    
    Note over GH: Documentation available at<br/>github.io/M5UnitUnified
```

**Doxygen Configuration**: Located at `docs/Doxyfile`, contains project-specific settings for API documentation generation.

**Deployment Strategy**: 
- **Trigger**: Release events or manual workflow dispatch
- **Target Branch**: `gh-pages`
- **Output Folder**: `docs/html/`
- **Doxygen Version**: 1.11.0 for consistency

**Manual Deployment**: Maintainers can manually trigger documentation updates without creating a release using the workflow_dispatch event.

Sources: [.github/workflows/doxygen-gh-pages.yml:1-27]()

---

## Development Best Practices

### Adapter Usage Patterns

When implementing new units:

- **I2C Units**: Use `m5::unit::Adapter` with `AdapterI2C` for standard I2C communication
- **GPIO Units**: Use `AdapterGPIO` for RMT-based protocols (e.g., WS2812B, DHT sensors)
- **UART Units**: Use `AdapterUART` for serial communication (e.g., GNSS, fingerprint modules)
- **SPI Units**: Use `AdapterSPI` for SPI devices (future expansion)

See [Adapter Pattern](#3.3) for architectural details.

### Component Lifecycle

Ensure proper lifecycle management:

1. **Construction**: Initialize default configuration, do not access hardware
2. **begin()**: Detect hardware, validate I2C address, perform initial configuration
3. **update()**: Acquire new measurements, update internal state, set `_updated` flag
4. **Access Methods**: Provide const getter methods for application data access

See [Component System](#3.1) for implementation requirements.

### Dependency Management

- New units should be added to `lib/M5Unit-{NAME}/` as separate libraries
- Update `platformio.ini` with `lib_deps` entries for external dependencies
- Use `lib_ignore = M5UnitUnified` in test environments to use local source

See [PlatformIO Configuration](#6.1) for dependency setup.

---

## Next Steps

- **Set up local environment**: Install PlatformIO and clang-format
- **Review CI workflows**: Understand automated checks in [CI/CD Pipeline](#8.1)
- **Study code standards**: Learn formatting rules in [Code Standards](#8.2)
- **Read contribution guide**: Follow procedures in [Contributing](#8.3)
- **Explore examples**: Study `examples/` directory for usage patterns
- **Check build system**: Review [PlatformIO Configuration](#6.1) for build matrix

---

Sources: [.github/workflows/clang-format-check.yml:1-70](), [.github/workflows/doxygen-gh-pages.yml:1-27](), [.github/workflows/Arduino-Lint-Check.yml:1-28](), [.github/ISSUE_TEMPLATE/bug-report.yml:1-83](), [.clang-format:1-167]()
