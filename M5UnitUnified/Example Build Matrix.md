M5UnitUnified Example Build Matrix

# Example Build Matrix

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [platformio.ini](platformio.ini)

</details>



## Purpose and Scope

This document explains the structure of the 45 build environments defined in `platformio.ini` that validate M5UnitUnified functionality across multiple M5Stack boards and usage patterns. The matrix systematically tests three basic example patterns and one complex demo across supported hardware platforms.

For information about the base PlatformIO configuration and inheritance hierarchy, see [PlatformIO Configuration](#6.1). For details about the 14 supported board configurations, see [Supported Devices](#6.2). For build type options like release, debug, and log levels, see [Build Options](#6.3).

## Matrix Structure Overview

The build matrix combines **4 example patterns** with **14 M5Stack boards** to create 45 distinct build environments. Not all examples are built for all boards due to complexity and hardware requirements.

### Environment Distribution

| Example Pattern | Board Count | Total Environments | Purpose |
|----------------|-------------|-------------------|---------|
| `Simple` | 14 (all boards) | 14 | Standard UnitUnified manager pattern with `Units.add()` and `Units.update()` |
| `SelfUpdate` | 14 (all boards) | 14 | Async update pattern using FreeRTOS tasks with `component_config.self_update` |
| `ComponentOnly` | 14 (all boards) | 14 | Direct component usage without UnitUnified manager |
| `MultipleUnits` | 3 (Core series only) | 3 | Complex multi-unit demo with PaHub2, multiple sensors, UI rendering |
| **Total** | | **45** | |

### Complete Environment Matrix

```mermaid
graph TB
    subgraph "14 Board Configurations"
        CORE["Core (grey)"]
        CORE2["Core2"]
        CORES3["CoreS3"]
        FIRE["Fire"]
        STAMPS3["StampS3"]
        DIAL["Dial"]
        ATOM["AtomMatrix"]
        ATOMS3["AtomS3"]
        ATOMS3R["AtomS3R"]
        NANOC6["NanoC6"]
        STICKPLUS["StickCPlus"]
        STICKPLUS2["StickCPlus2"]
        PAPER["Paper"]
        COREINK["CoreInk"]
    end
    
    subgraph "Example Patterns (examples/Basic/)"
        SIMPLE["Simple<br/>━━━━━━━━<br/>Standard Manager<br/>Units.add()<br/>Units.update()"]
        SELF["SelfUpdate<br/>━━━━━━━━<br/>FreeRTOS Task<br/>self_update flag<br/>Async polling"]
        COMP["ComponentOnly<br/>━━━━━━━━<br/>No Manager<br/>Direct assign()<br/>Manual update()"]
    end
    
    subgraph "Demo Pattern (examples/demo/)"
        MULTI["MultipleUnits<br/>━━━━━━━━<br/>PaHub2 + 4 Units<br/>4 FreeRTOS Tasks<br/>Semaphore Sync<br/>UI Rendering"]
    end
    
    SIMPLE --> CORE
    SIMPLE --> CORE2
    SIMPLE --> CORES3
    SIMPLE --> FIRE
    SIMPLE --> STAMPS3
    SIMPLE --> DIAL
    SIMPLE --> ATOM
    SIMPLE --> ATOMS3
    SIMPLE --> ATOMS3R
    SIMPLE --> NANOC6
    SIMPLE --> STICKPLUS
    SIMPLE --> STICKPLUS2
    SIMPLE --> PAPER
    SIMPLE --> COREINK
    
    SELF --> CORE
    SELF --> CORE2
    SELF --> CORES3
    SELF --> FIRE
    SELF --> STAMPS3
    SELF --> DIAL
    SELF --> ATOM
    SELF --> ATOMS3
    SELF --> ATOMS3R
    SELF --> NANOC6
    SELF --> STICKPLUS
    SELF --> STICKPLUS2
    SELF --> PAPER
    SELF --> COREINK
    
    COMP --> CORE
    COMP --> CORE2
    COMP --> CORES3
    COMP --> FIRE
    COMP --> STAMPS3
    COMP --> DIAL
    COMP --> ATOM
    COMP --> ATOMS3
    COMP --> ATOMS3R
    COMP --> NANOC6
    COMP --> STICKPLUS
    COMP --> STICKPLUS2
    COMP --> PAPER
    COMP --> COREINK
    
    MULTI --> CORE
    MULTI --> CORE2
    MULTI --> CORES3
```

**Sources:** [platformio.ini:164-352]()

## Environment Naming Convention

Environment names follow a strict pattern: `<ExampleName>_<BoardName>`

```mermaid
graph LR
    ENV["env:Simple_CoreS3"]
    
    ENV --> PATTERN["Pattern: Simple"]
    ENV --> BOARD["Board: CoreS3"]
    
    PATTERN --> FILTER["build_src_filter:<br/>+&lt;../examples/Basic/Simple&gt;"]
    BOARD --> EXTENDS["extends: CoreS3"]
    
    EXTENDS --> CONFIG["Board Config:<br/>board = m5stack-cores3<br/>platform = espressif32"]
```

**Example environment definitions:**

| Environment | Extends | Example Path |
|------------|---------|--------------|
| `env:Simple_Core` | `Core, option_release, example` | `examples/Basic/Simple` |
| `env:SelfUpdate_CoreS3` | `CoreS3, option_release, example` | `examples/Basic/SelfUpdate` |
| `env:ComponentOnly_AtomS3` | `AtomS3, option_release, example` | `examples/Basic/ComponentOnly` |
| `env:MultipleUnits_Core2` | `Core2, option_release, demo` | `examples/demo/MultipleUnits` |

**Sources:** [platformio.ini:164-352]()

## Inheritance Hierarchy

Each environment inherits configuration through PlatformIO's `extends` directive, creating a multi-level hierarchy:

```mermaid
graph TD
    ENV_BASE["[env] Base Section<br/>━━━━━━━━━━━━━━<br/>build_flags: -Wall -Wextra -Werror<br/>test_framework: googletest<br/>lib_deps: M5Unified, M5Utility, M5HAL"]
    
    M5BASE["[m5base]<br/>━━━━━━━━━━━━━━<br/>platform: espressif32 @6.8.1<br/>framework: arduino<br/>upload_speed: 1500000"]
    
    BOARD["[CoreS3]<br/>━━━━━━━━━━━━━━<br/>extends: m5base<br/>board: m5stack-cores3"]
    
    OPTION["[option_release]<br/>━━━━━━━━━━━━━━<br/>build_type: release<br/>CORE_DEBUG_LEVEL: 3"]
    
    EXAMPLE["[example]<br/>━━━━━━━━━━━━━━<br/>lib_deps: M5Unit-ENV"]
    
    FINAL["[env:Simple_CoreS3]<br/>━━━━━━━━━━━━━━<br/>extends: CoreS3, option_release, example<br/>build_src_filter: +&lt;../examples/Basic/Simple&gt;"]
    
    ENV_BASE --> M5BASE
    M5BASE --> BOARD
    
    BOARD --> FINAL
    OPTION --> FINAL
    EXAMPLE --> FINAL
```

**The inheritance chain for `env:Simple_CoreS3`:**

1. `[env]` - Base configuration with compiler flags and test framework
2. `[m5base]` - M5Stack-specific platform settings
3. `[CoreS3]` - CoreS3 board configuration
4. `[option_release]` - Release build type with log level 3
5. `[example]` - Example-specific dependencies (M5Unit-ENV)
6. `[env:Simple_CoreS3]` - Final environment with source filter

**Sources:** [platformio.ini:6-174]()

## Build Source Filtering Mechanism

The `build_src_filter` directive controls which source files are compiled for each environment. This allows a single `src/` directory to contain multiple example programs.

### Filter Syntax

```ini
build_src_filter = +<*> -<.git/> -<.svn/> +<../examples/Basic/Simple>
```

| Directive | Meaning |
|-----------|---------|
| `+<*>` | Include all files from `src/` by default |
| `-<.git/>` | Exclude `.git/` directory |
| `-<.svn/>` | Exclude `.svn/` directory |
| `+<../examples/Basic/Simple>` | Include files from this example directory |

### Example Directory Structure Mapping

```mermaid
graph TD
    ROOT["Repository Root"]
    
    SRC["src/<br/>M5UnitUnified Library"]
    EXAMPLES["examples/"]
    
    BASIC["Basic/"]
    DEMO["demo/"]
    
    SIMPLE["Simple/<br/>Simple.ino<br/>Standard manager pattern"]
    SELF["SelfUpdate/<br/>SelfUpdate.ino<br/>FreeRTOS task pattern"]
    COMP["ComponentOnly/<br/>ComponentOnly.ino<br/>Direct component pattern"]
    
    MULTI["MultipleUnits/<br/>MultipleUnits.ino<br/>Complex multi-unit demo"]
    
    ROOT --> SRC
    ROOT --> EXAMPLES
    
    EXAMPLES --> BASIC
    EXAMPLES --> DEMO
    
    BASIC --> SIMPLE
    BASIC --> SELF
    BASIC --> COMP
    
    DEMO --> MULTI
    
    SRC -.."Always compiled<br/>(library source)".-> SRC
    SIMPLE -.."build_src_filter<br/>+<../examples/Basic/Simple>".-> SIMPLE
    SELF -.."build_src_filter<br/>+<../examples/Basic/SelfUpdate>".-> SELF
    COMP -.."build_src_filter<br/>+<../examples/Basic/ComponentOnly>".-> COMP
    MULTI -.."build_src_filter<br/>+<../examples/demo/MultipleUnits>".-> MULTI
```

### How Filtering Works

For environment `env:Simple_Core`:
1. Start with `src/` directory (M5UnitUnified library source)
2. Exclude version control directories
3. Add `examples/Basic/Simple/Simple.ino`
4. Compile library + example together

This ensures each environment builds the library plus exactly one example application.

**Sources:** [platformio.ini:166-352]()

## Dependency Management by Example Type

Different examples require different external M5Unit libraries, managed through inheritance from `[example]` or `[demo]` sections.

### Basic Examples Dependencies

```ini
[example]
lib_deps=${env.lib_deps}
  m5stack/M5Unit-ENV
```

The `[example]` section provides minimal dependencies for basic usage patterns:
- Inherits base dependencies: `M5Unified`, `M5Utility`, `M5HAL`
- Adds: `M5Unit-ENV` (provides UnitCO2 used in examples)

**All Simple, SelfUpdate, and ComponentOnly environments extend this section.**

**Sources:** [platformio.ini:159-161]()

### MultipleUnits Demo Dependencies

```ini
[demo]
lib_deps=${env.lib_deps}
  m5stack/M5Unit-HUB
  m5stack/M5Unit-ENV
  m5stack/M5Unit-METER
  m5stack/M5Unit-HEART
```

The `[demo]` section provides comprehensive dependencies for the complex multi-unit demo:
- Inherits base dependencies
- Adds: `M5Unit-HUB` (UnitPaHub2)
- Adds: `M5Unit-ENV` (UnitENV3, UnitTVOC)
- Adds: `M5Unit-METER` (UnitVmeter)
- Adds: `M5Unit-HEART` (UnitHEART)

**Only MultipleUnits environments extend this section.**

**Sources:** [platformio.ini:335-340]()

### Dependency Comparison

| Example Type | Extends | Additional Libraries | Unit Count |
|-------------|---------|---------------------|------------|
| Simple, SelfUpdate, ComponentOnly | `[example]` | M5Unit-ENV only | 1 unit (UnitCO2) |
| MultipleUnits | `[demo]` | HUB, ENV, METER, HEART | 5 units (PaHub2 + 4 sensors) |

## Complete Environment Listing

### Simple Example Environments (14)

| Environment Name | Board | Lines |
|-----------------|-------|-------|
| `env:Simple_Core` | m5stack-grey | [164-166]() |
| `env:Simple_Core2` | m5stack-core2 | [168-170]() |
| `env:Simple_CoreS3` | m5stack-cores3 | [172-174]() |
| `env:Simple_Fire` | m5stack-fire | [176-178]() |
| `env:Simple_StampS3` | m5stack-stamps3 | [180-182]() |
| `env:Simple_Dial` | m5stack-stamps3 (+ M5Dial lib) | [184-186]() |
| `env:Simple_AtomMatrix` | m5stack-atom | [188-190]() |
| `env:Simple_AtomS3` | m5stack-atoms3 | [192-194]() |
| `env:Simple_AtomS3R` | m5stack-atoms3r | [196-198]() |
| `env:Simple_NanoC6` | m5stack-nanoc6 | [200-202]() |
| `env:Simple_StickCPlus` | m5stick-c | [204-206]() |
| `env:Simple_StickCPlus2` | m5stick-cplus2 | [208-210]() |
| `env:Simple_Paper` | m5stack-fire | [212-214]() |
| `env:Simple_CoreInk` | m5stack-coreink | [216-218]() |

**Sources:** [platformio.ini:164-218]()

### SelfUpdate Example Environments (14)

| Environment Name | Board | Lines |
|-----------------|-------|-------|
| `env:SelfUpdate_Core` | m5stack-grey | [221-223]() |
| `env:SelfUpdate_Core2` | m5stack-core2 | [225-227]() |
| `env:SelfUpdate_CoreS3` | m5stack-cores3 | [229-231]() |
| `env:SelfUpdate_Fire` | m5stack-fire | [233-235]() |
| `env:SelfUpdate_StampS3` | m5stack-stamps3 | [237-239]() |
| `env:SelfUpdate_Dial` | m5stack-stamps3 (+ M5Dial lib) | [241-243]() |
| `env:SelfUpdate_AtomMatrix` | m5stack-atom | [245-247]() |
| `env:SelfUpdate_AtomS3` | m5stack-atoms3 | [249-251]() |
| `env:SelfUpdate_AtomS3R` | m5stack-atoms3r | [253-255]() |
| `env:SelfUpdate_NanoC6` | m5stack-nanoc6 | [257-259]() |
| `env:SelfUpdate_StickCPlus` | m5stick-c | [261-263]() |
| `env:SelfUpdate_StickCPlus2` | m5stick-cplus2 | [265-267]() |
| `env:SelfUpdate_Paper` | m5stack-fire | [269-271]() |
| `env:SelfUpdate_CoreInk` | m5stack-coreink | [273-275]() |

**Sources:** [platformio.ini:221-275]()

### ComponentOnly Example Environments (14)

| Environment Name | Board | Lines |
|-----------------|-------|-------|
| `env:ComponentOnly_Core` | m5stack-grey | [278-280]() |
| `env:ComponentOnly_Core2` | m5stack-core2 | [282-284]() |
| `env:ComponentOnly_CoreS3` | m5stack-cores3 | [286-288]() |
| `env:ComponentOnly_Fire` | m5stack-fire | [290-292]() |
| `env:ComponentOnly_StampS3` | m5stack-stamps3 | [294-296]() |
| `env:ComponentOnly_Dial` | m5stack-stamps3 (+ M5Dial lib) | [298-300]() |
| `env:ComponentOnly_AtomMatrix` | m5stack-atom | [302-304]() |
| `env:ComponentOnly_AtomS3` | m5stack-atoms3 | [306-308]() |
| `env:ComponentOnly_AtomS3R` | m5stack-atoms3r | [310-312]() |
| `env:ComponentOnly_NanoC6` | m5stack-nanoc6 | [314-316]() |
| `env:ComponentOnly_StickCPlus` | m5stick-c | [318-320]() |
| `env:ComponentOnly_StickCPlus2` | m5stick-cplus2 | [322-324]() |
| `env:ComponentOnly_Paper` | m5stack-fire | [326-328]() |
| `env:ComponentOnly_CoreInk` | m5stack-coreink | [330-332]() |

**Sources:** [platformio.ini:278-332]()

### MultipleUnits Demo Environments (3)

| Environment Name | Board | Lines |
|-----------------|-------|-------|
| `env:MultipleUnits_Core` | m5stack-grey | [342-344]() |
| `env:MultipleUnits_Core2` | m5stack-core2 | [346-348]() |
| `env:MultipleUnits_CoreS3` | m5stack-cores3 | [350-352]() |

**Note:** MultipleUnits is only built for Core series boards due to complexity requiring larger displays and more RAM for concurrent FreeRTOS tasks.

**Sources:** [platformio.ini:342-352]()

## Building Specific Environments

### Build Single Environment

```bash
pio run -e Simple_CoreS3
```

### Build All Simple Environments

```bash
pio run -e Simple_Core -e Simple_Core2 -e Simple_CoreS3 # ... etc
```

### Build All Environments for One Board

```bash
pio run -e Simple_CoreS3 -e SelfUpdate_CoreS3 -e ComponentOnly_CoreS3 -e MultipleUnits_CoreS3
```

### Upload to Specific Board

```bash
pio run -e Simple_CoreS3 --target upload
```

## Matrix Design Rationale

The 45-environment matrix validates:

1. **Pattern Portability**: All three basic patterns (Simple, SelfUpdate, ComponentOnly) work on all 14 boards
2. **Hardware Abstraction**: Library adapters function correctly across ESP32, ESP32-S3, and ESP32-C6 variants
3. **Feature Scaling**: Complex multi-unit scenarios work on boards with sufficient resources
4. **Dependency Isolation**: Example and demo dependencies remain separate and manageable

**Sources:** [platformio.ini:164-352](), [README.md:236-238]()
