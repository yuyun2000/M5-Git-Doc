M5UnitUnified Supported Devices

# Supported Devices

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



## Purpose and Scope

This page documents the 14 M5Stack devices supported by M5UnitUnified through PlatformIO board configurations. Each device configuration inherits from a common `[m5base]` profile and specifies the appropriate PlatformIO board identifier. Three devices require custom board definition files to support hardware not yet available in the standard PlatformIO board database.

For information about the PlatformIO configuration hierarchy and inheritance structure, see [PlatformIO Configuration](#6.1). For build types and logging levels, see [Build Options](#6.3).

## Supported Device List

M5UnitUnified supports 14 M5Stack devices across five product categories:

| Category | Device | Board ID | ESP32 Variant | Custom JSON |
|----------|--------|----------|---------------|-------------|
| **Core Series** | Core (grey) | `m5stack-grey` | ESP32 | No |
| | Core2 | `m5stack-core2` | ESP32 | No |
| | CoreS3 | `m5stack-cores3` | ESP32-S3 | No |
| **Compact Modules** | Fire | `m5stack-fire` | ESP32 | No |
| | StampS3 | `m5stack-stamps3` | ESP32-S3 | No |
| | Dial | `m5stack-stamps3` | ESP32-S3 | No |
| **Atom Series** | AtomMatrix | `m5stack-atom` | ESP32 | No |
| | AtomS3 | `m5stack-atoms3` | ESP32-S3 | No |
| | AtomS3R | `m5stack-atoms3r` | ESP32-S3 | Yes |
| **IoT & Wearable** | NanoC6 | `m5stack-nanoc6` | ESP32-C6 | Yes |
| | StickCPlus | `m5stick-c` | ESP32 | No |
| | StickCPlus2 | `m5stick-cplus2` | ESP32 | Yes |
| **E-Paper** | Paper | `m5stack-fire` | ESP32 | No |
| | CoreInk | `m5stack-coreink` | ESP32 | No |

**Sources:** [platformio.ini:30-110](), [pio_project/platformio.ini:57-139]()

## Board Configuration Architecture

```mermaid
graph TB
    subgraph "Base Configuration Layer"
        ENV["[env]<br/>━━━━━━━━━━━<br/>build_flags<br/>test_framework<br/>lib_deps"]
        
        M5BASE["[m5base]<br/>━━━━━━━━━━━<br/>platform: espressif32@6.8.1<br/>framework: arduino<br/>monitor_speed: 115200<br/>upload_speed: 1500000"]
        
        ENV --> M5BASE
    end
    
    subgraph "Core Series - ESP32 / ESP32-S3"
        CORE["[Core]<br/>board: m5stack-grey"]
        CORE2["[Core2]<br/>board: m5stack-core2"]
        CORES3["[CoreS3]<br/>board: m5stack-cores3"]
        
        M5BASE --> CORE
        M5BASE --> CORE2
        M5BASE --> CORES3
    end
    
    subgraph "Compact Modules - ESP32 / ESP32-S3"
        FIRE["[Fire]<br/>board: m5stack-fire"]
        STAMPS3["[StampS3]<br/>board: m5stack-stamps3"]
        DIAL["[Dial]<br/>board: m5stack-stamps3<br/>lib_deps: M5Dial"]
        
        M5BASE --> FIRE
        M5BASE --> STAMPS3
        M5BASE --> DIAL
    end
    
    subgraph "Atom Series - ESP32 / ESP32-S3"
        ATOM["[AtomMatrix]<br/>board: m5stack-atom"]
        ATOMS3["[AtomS3]<br/>board: m5stack-atoms3"]
        ATOMS3R["[AtomS3R]<br/>board: m5stack-atoms3r<br/>Custom JSON"]
        
        M5BASE --> ATOM
        M5BASE --> ATOMS3
        M5BASE --> ATOMS3R
    end
    
    subgraph "IoT & Wearable - ESP32 / ESP32-C6"
        NANOC6["[NanoC6]<br/>board: m5stack-nanoc6<br/>platform: git<br/>ESP32-C6<br/>Custom JSON"]
        STICKC["[StickCPlus]<br/>board: m5stick-c"]
        STICKC2["[StickCPlus2]<br/>board: m5stick-cplus2<br/>Custom JSON"]
        
        M5BASE --> NANOC6
        M5BASE --> STICKC
        M5BASE --> STICKC2
    end
    
    subgraph "E-Paper - ESP32"
        PAPER["[Paper]<br/>board: m5stack-fire"]
        COREINK["[CoreInk]<br/>board: m5stack-coreink"]
        
        M5BASE --> PAPER
        M5BASE --> COREINK
    end
```

**Diagram: Board Configuration Inheritance Structure**

All device configurations extend from `[m5base]`, which provides common settings for the Arduino framework on espressif32 platform. Each device section defines only its specific `board` identifier and any additional dependencies.

**Sources:** [platformio.ini:18-110](), [pio_project/platformio.ini:45-139]()

## ESP32 Variant Support

M5UnitUnified supports three ESP32 microcontroller variants through appropriate PlatformIO board definitions:

### ESP32 (Original)

The original ESP32 with dual-core Xtensa LX6 processors. Supported devices:

- **Core (grey)**: `m5stack-grey`
- **Core2**: `m5stack-core2`
- **Fire**: `m5stack-fire`
- **AtomMatrix**: `m5stack-atom`
- **StickCPlus**: `m5stick-c`
- **StickCPlus2**: `m5stick-cplus2` (8MB flash with PSRAM)
- **Paper**: Uses `m5stack-fire` board definition
- **CoreInk**: `m5stack-coreink`

**Sources:** [platformio.ini:30-49](), [platformio.ini:91-109]()

### ESP32-S3

ESP32-S3 variant with improved performance and USB OTG support. Supported devices:

- **CoreS3**: `m5stack-cores3`
- **StampS3**: `m5stack-stamps3` (includes M5Capsule, DinMeter)
- **Dial**: Uses `m5stack-stamps3` with additional `M5Dial` library
- **AtomS3**: `m5stack-atoms3`
- **AtomS3R**: `m5stack-atoms3r` (requires custom board definition)

**Sources:** [platformio.ini:42-78](), [pio_project/boards/m5stack-atoms3r.json:1-42]()

### ESP32-C6

ESP32-C6 variant with RISC-V single-core processor and WiFi 6 support. Supported devices:

- **NanoC6**: `m5stack-nanoc6` (requires custom board definition and platform override)

The NanoC6 configuration requires special platform packages from Git repositories to support the ESP32-C6 architecture:

```ini
platform = https://github.com/platformio/platform-espressif32.git
platform_packages =
    platformio/framework-arduinoespressif32 @ https://github.com/espressif/arduino-esp32.git#3.0.7
    platformio/framework-arduinoespressif32-libs @ https://github.com/espressif/esp32-arduino-libs.git#idf-release/v5.1
```

**Sources:** [platformio.ini:81-89](), [pio_project/platformio.ini:108-118](), [pio_project/boards/m5stack-nanoc6.json:1-34]()

## Custom Board Definitions

Three devices require custom board definition JSON files located in `pio_project/boards/` because they are not yet available in PlatformIO's standard board database:

### AtomS3R - m5stack-atoms3r.json

```mermaid
graph LR
    ATOMS3R["AtomS3R Configuration"]
    JSON["m5stack-atoms3r.json"]
    
    ATOMS3R --> JSON
    
    JSON --> MCU["mcu: esp32s3"]
    JSON --> FLASH["flash_size: 8MB"]
    JSON --> RAM["maximum_ram_size: 327680"]
    JSON --> VARIANT["variant: m5stack_atoms3"]
    JSON --> FLAGS["extra_flags:<br/>-DARDUINO_M5STACK_ATOMS3R<br/>-DBOARD_HAS_PSRAM<br/>-DARDUINO_USB_MODE=1<br/>-DARDUINO_USB_CDC_ON_BOOT=1"]
```

**Diagram: AtomS3R Custom Board Configuration**

Key features:
- ESP32-S3 with 8MB flash and PSRAM
- QIO OPI memory mode
- USB CDC on boot enabled
- Custom Arduino board identifier: `ARDUINO_M5STACK_ATOMS3R`

**Sources:** [pio_project/boards/m5stack-atoms3r.json:1-42]()

### NanoC6 - m5stack-nanoc6.json

```mermaid
graph LR
    NANOC6["NanoC6 Configuration"]
    JSON["m5stack-nanoc6.json"]
    
    NANOC6 --> JSON
    
    JSON --> MCU["mcu: esp32c6"]
    JSON --> FLASH["flash_size: 4MB"]
    JSON --> RAM["maximum_ram_size: 327680"]
    JSON --> VARIANT["variant: esp32c6"]
    JSON --> FLAGS["extra_flags:<br/>-DARDUINO_M5STACK_NANOC6"]
    JSON --> DEBUG["openocd_target:<br/>esp32c6.cfg"]
```

**Diagram: NanoC6 Custom Board Configuration**

Key features:
- ESP32-C6 RISC-V architecture with 4MB flash
- WiFi 6 support (configured at application level)
- Custom Arduino board identifier: `ARDUINO_M5STACK_NANOC6`
- Requires bleeding-edge platform packages from Git (Arduino 3.0.7, IDF 5.1)

The NanoC6 is the only device requiring platform override in addition to custom board JSON.

**Sources:** [pio_project/boards/m5stack-nanoc6.json:1-34](), [platformio.ini:81-89]()

### StickCPlus2 - m5stick-cplus2.json

```mermaid
graph LR
    STICKC2["StickCPlus2 Configuration"]
    JSON["m5stick-cplus2.json"]
    
    STICKC2 --> JSON
    
    JSON --> MCU["mcu: esp32"]
    JSON --> FLASH["flash_size: 8MB"]
    JSON --> RAM["maximum_ram_size: 327680"]
    JSON --> VARIANT["variant: m5stick_c"]
    JSON --> PART["partitions:<br/>default_8MB.csv"]
    JSON --> FLAGS["extra_flags:<br/>-DM5STACK_M5STICK_CPLUS2<br/>-DBOARD_HAS_PSRAM<br/>-mfix-esp32-psram-cache-*"]
```

**Diagram: StickCPlus2 Custom Board Configuration**

Key features:
- Original ESP32 with 8MB flash and PSRAM
- PSRAM cache issue mitigation flags
- Custom Arduino board identifier: `M5STACK_M5STICK_CPLUS2`
- Uses `m5stick_c` variant but with 8MB partition scheme

**Sources:** [pio_project/boards/m5stick-cplus2.json:1-41]()

## Common Base Configuration

All devices inherit from the `[m5base]` configuration section, which provides:

| Setting | Value | Purpose |
|---------|-------|---------|
| `platform` | `espressif32 @6.8.1` | Arduino-ESP32 2.0.4+ compatible platform |
| `framework` | `arduino` | Arduino framework (ESP-IDF supported in future) |
| `monitor_speed` | `115200` | Serial monitor baud rate |
| `upload_speed` | `1500000` | Flash upload speed (1.5 Mbps) |
| `test_speed` | `115200` | Test framework serial speed |
| `monitor_filters` | `esp32_exception_decoder, time` | Serial monitor filters for debugging |
| `test_filter` | `embedded/test_update` | Default embedded test filter |
| `test_ignore` | `native/*` | Ignore native tests on embedded targets |

**Sources:** [platformio.ini:18-28](), [pio_project/platformio.ini:45-55]()

## Board-Specific Dependencies

Most boards use only the common dependencies from `[env]`:

```ini
lib_deps = m5stack/M5Unified
    m5stack/M5Utility
    m5stack/M5HAL
```

Two boards require additional libraries:

### Dial Board

```ini
[Dial]
extends = m5base
board = m5stack-stamps3
lib_deps = ${env.lib_deps}
    m5stack/M5Dial
```

The Dial adds the `M5Dial` library for its rotary encoder and UI components while sharing the same `m5stack-stamps3` board as StampS3.

**Sources:** [platformio.ini:58-62](), [pio_project/platformio.ini:85-89]()

### NanoC6 Board (Development Environment)

In the development `platformio.ini` (pio_project), NanoC6 ignores the `bsec2` library due to incompatibility with ESP32-C6:

```ini
[NanoC6]
lib_ignore = ${env.lib_ignore}
    bsec2
```

**Sources:** [pio_project/platformio.ini:117-118]()

## Build Environment Generation

Each board configuration is used to generate multiple build environments through the example filtering mechanism. For a board like `Core`, the system generates:

- `env:Simple_Core` - Standard UnitUnified manager pattern
- `env:SelfUpdate_Core` - Manual update pattern with FreeRTOS tasks
- `env:ComponentOnly_Core` - Direct component usage without manager
- `env:MultipleUnits_Core` - Complex multi-unit demonstration

This results in 45 total build environments across 14 devices. See [Example Build Matrix](#6.4) for details on environment generation.

**Sources:** [platformio.ini:164-352]()

## Special Board Notes

### StampS3 Family

The `StampS3` board identifier covers multiple physical products:
- M5StampS3
- M5Capsule (StampS3 with enclosure)
- DinMeter (StampS3 in DIN rail housing)

All share the same `m5stack-stamps3` board definition.

**Sources:** [platformio.ini:52-56]()

### Paper and CoreInk

Both devices in the E-Paper category use existing board definitions:
- **Paper**: Uses `m5stack-fire` board (same ESP32 configuration)
- **CoreInk**: Has dedicated `m5stack-coreink` board

**Sources:** [platformio.ini:102-110]()

### Fire Board Reuse

The `m5stack-fire` board definition is reused by the Paper device, demonstrating that board IDs represent hardware capabilities rather than specific product names.

**Sources:** [platformio.ini:47-50](), [platformio.ini:102-105]()

## Port Availability Matrix

Different M5Stack devices have different port configurations for connecting units:

| Device Category | Port A (I2C) | Port B (GPIO/I2C) | Port C (UART) | Notes |
|-----------------|--------------|-------------------|---------------|-------|
| Core Series | Yes | Yes | Yes | Full port complement |
| Compact Modules | Yes | Varies | Varies | StampS3 has limited ports |
| Atom Series | Yes | No | No | Single Grove port (Port A) |
| IoT & Wearable | Yes | No | Varies | Minimal port selection |
| E-Paper | Yes | No | Yes | Paper has Port A + Port C |

Application code should use `M5.getPin()` to query available ports and fall back to Port A when other ports are unavailable, as demonstrated in the README examples.

**Sources:** [README.md:99-111](), [README.md:140-148]()
