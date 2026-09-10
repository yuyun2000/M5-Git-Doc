M5UnitUnified Build System

# Build System

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [pio_project/boards/m5stack-atoms3r.json](pio_project/boards/m5stack-atoms3r.json)
- [pio_project/boards/m5stack-nanoc6.json](pio_project/boards/m5stack-nanoc6.json)
- [pio_project/boards/m5stick-cplus2.json](pio_project/boards/m5stick-cplus2.json)
- [pio_project/platformio.ini](pio_project/platformio.ini)
- [pio_project/test/unit_unified_test.cpp](pio_project/test/unit_unified_test.cpp)
- [platformio.ini](platformio.ini)

</details>



## Overview

M5UnitUnified uses PlatformIO as its build system to manage compilation across the M5Stack device ecosystem. The build system generates 45+ build environments from a single configuration file, supporting 14 different M5Stack boards with three basic examples and one complex demo application.

The build system provides:
- **Cross-platform compilation** for 14 M5Stack ESP32 devices
- **Configuration inheritance** to minimize duplication
- **Multiple build variants** (release, debug, log, map)
- **Example filtering** to build specific applications
- **Integrated testing** with GoogleTest framework

For information about using PlatformIO to build examples, see [Installation](#2.1). For testing infrastructure details, see [Testing](#7).

---

## Build System Files

M5UnitUnified contains two `platformio.ini` configurations serving different purposes:

| File | Purpose | Environments |
|------|---------|--------------|
| [platformio.ini:1-354]() | Example builds for end users | 45 environments (3 examples × 14 boards + 1 demo × 3 boards) |
| [pio_project/platformio.ini:1-274]() | Unit tests for CI/CD and development | 14 test environments (1 per board) |

Both configurations share the same hierarchical inheritance pattern and device definitions.

### Configuration Hierarchy Diagram

```mermaid
graph TB
    ENV["[env]<br/>build_flags<br/>test_framework<br/>lib_deps"]
    M5BASE["[m5base]<br/>platform=espressif32@6.8.1<br/>framework=arduino<br/>monitor_speed=115200"]
    
    subgraph "14 Device Configs"
        CORE["[Core]<br/>board=m5stack-grey"]
        CORES3["[CoreS3]<br/>board=m5stack-cores3"]
        ATOMS3R["[AtomS3R]<br/>board=m5stack-atoms3r"]
        NANOC6["[NanoC6]<br/>board=m5stack-nanoc6"]
        OTHER["...10 more boards"]
    end
    
    subgraph "Build Variants"
        OPT_REL["[option_release]<br/>CORE_DEBUG_LEVEL=3"]
        OPT_DBG["[option_debug]<br/>CORE_DEBUG_LEVEL=5"]
        OPT_MORE["option_log<br/>option_map"]
    end
    
    subgraph "Example Deps"
        EX["[example]<br/>M5Unit-ENV"]
        DEMO["[demo]<br/>M5Unit-HUB<br/>M5Unit-METER"]
    end
    
    subgraph "Generated Envs"
        GEN1["[env:Simple_Core]<br/>extends=Core,option_release,example<br/>build_src_filter=examples/Basic/Simple"]
        GEN2["[env:SelfUpdate_CoreS3]<br/>extends=CoreS3,option_release,example"]
        GEN3["[env:MultipleUnits_Core2]<br/>extends=Core2,option_release,demo"]
        GENN["...42 more envs"]
    end
    
    ENV -->|"extends"| M5BASE
    M5BASE -->|"extends"| CORE
    M5BASE -->|"extends"| CORES3
    M5BASE -->|"extends"| ATOMS3R
    M5BASE -->|"extends"| NANOC6
    M5BASE -->|"extends"| OTHER
    
    ENV -->|"defines"| OPT_REL
    ENV -->|"defines"| OPT_DBG
    ENV -->|"defines"| OPT_MORE
    
    ENV -->|"defines"| EX
    ENV -->|"defines"| DEMO
    
    CORE -->|"extends"| GEN1
    CORES3 -->|"extends"| GEN2
    OPT_REL -->|"extends"| GEN1
    OPT_REL -->|"extends"| GEN2
    OPT_REL -->|"extends"| GEN3
    EX -->|"extends"| GEN1
    EX -->|"extends"| GEN2
    DEMO -->|"extends"| GEN3
```

**Sources:** [platformio.ini:1-354]()

---

## Configuration Inheritance

The build system uses PlatformIO's `extends` mechanism to create a four-level inheritance hierarchy:

### Inheritance Levels Diagram

```mermaid
graph TB
    ENV["Level 1: [env]<br/>━━━━━━━━━━━━━━━<br/>build_flags=-Wall -Wextra<br/>test_framework=googletest<br/>lib_deps=M5Unified,M5Utility,M5HAL"]
    
    M5BASE["Level 2: [m5base]<br/>━━━━━━━━━━━━━━━<br/>extends=env<br/>platform=espressif32@6.8.1<br/>monitor_speed=115200<br/>upload_speed=1500000"]
    
    DEVICE["Level 3: Device Configs<br/>━━━━━━━━━━━━━━━<br/>[Core] extends=m5base<br/>board=m5stack-grey"]
    
    FINAL["Level 4: Build Environments<br/>━━━━━━━━━━━━━━━<br/>[env:Simple_Core]<br/>extends=Core,option_release,example<br/>build_src_filter=examples/Basic/Simple"]
    
    ENV -->|"inherits"| M5BASE
    M5BASE -->|"inherits"| DEVICE
    DEVICE -->|"inherits"| FINAL
```

### Inheritance Flow

1. **[env]** - Global compiler flags, test framework, core library dependencies
2. **[m5base]** - ESP32 platform version, serial speeds, monitor filters
3. **[Core] / [CoreS3] / etc.** - Board-specific settings (14 configurations)
4. **[env:Simple_Core] / etc.** - Final environments with example filtering (45+ configurations)

Each level adds or overrides settings from its parent. The `extends` directive supports multiple inheritance, allowing environments to inherit from a device configuration, build option, and example dependencies simultaneously.

### Example: Simple_Core Inheritance Chain

```ini
[env:Simple_Core]
extends=Core, option_release, example
build_src_filter = +<*> -<.git/> -<.svn/> +<../examples/Basic/Simple>
```

This environment inherits:
- `Core` → `m5base` → `env` (device chain)
- `option_release` → `env` (build flags)
- `example` → `env` (dependencies)

**Sources:** [platformio.ini:6-28](), [platformio.ini:30-110](), [platformio.ini:164-218]()

---

## Build Process

### Build Execution Flow

```mermaid
sequenceDiagram
    participant User
    participant PIO as "platformio core"
    participant Config as "platformio.ini"
    participant LDF as "Library Dependency Finder"
    participant Compiler as "xtensa-esp32-gcc"
    participant Uploader as "esptool.py"
    
    User->>PIO: "pio run -e Simple_Core"
    PIO->>Config: "Parse [env:Simple_Core]"
    Config->>Config: "Resolve extends chain"
    Note over Config: "[Core]→[m5base]→[env]<br/>[option_release]→[env]<br/>[example]→[env]"
    Config-->>PIO: "Merged configuration"
    
    PIO->>LDF: "Resolve lib_deps"
    LDF->>LDF: "Download dependencies"
    Note over LDF: "M5Unified<br/>M5Utility<br/>M5HAL<br/>M5Unit-ENV"
    LDF-->>PIO: "Libraries ready"
    
    PIO->>Compiler: "Compile sources"
    Note over Compiler: "build_flags=-Wall -Wextra<br/>-DCORE_DEBUG_LEVEL=3<br/>Source filter: examples/Basic/Simple"
    Compiler-->>PIO: "firmware.bin"
    
    User->>PIO: "pio run -t upload"
    PIO->>Uploader: "Upload at 1500000 baud"
    Uploader-->>User: "Flash complete"
```

### Common Build Commands

| Command | Action |
|---------|--------|
| `pio run -e Simple_Core` | Build Simple example for M5Stack Core |
| `pio run -e Simple_Core -t upload` | Build and upload firmware |
| `pio run -e Simple_Core -t monitor` | Build, upload, and open serial monitor |
| `pio test -e test_Core` | Run GoogleTest unit tests on Core |
| `pio run -l` | List all 45+ available build environments |

**Sources:** [platformio.ini:164-218](), [platformio.ini:6-28]()

---

## Summary

The M5UnitUnified build system provides:

1. **Hierarchical Configuration:** Four inheritance levels (env → m5base → device → environment)
2. **14 Device Support:** Complete M5Stack hardware family coverage
3. **4 Build Options:** Release, log, debug, and map configurations
4. **70+ Environments:** Comprehensive test matrix through combinatorial generation
5. **Custom Boards:** Extended support through JSON board definitions
6. **Flexible Dependencies:** Modular library inclusion at multiple levels
7. **Integrated Testing:** GoogleTest framework with per-device test environments

This architecture enables a single codebase to support the entire M5Stack ecosystem while maintaining build configuration simplicity through inheritance and composition patterns.
