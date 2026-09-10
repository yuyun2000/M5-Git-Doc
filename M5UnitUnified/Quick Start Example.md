M5UnitUnified Quick Start Example

# Quick Start Example

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [examples/Basic/ComponentOnly/ComponentOnly.ino](examples/Basic/ComponentOnly/ComponentOnly.ino)
- [examples/Basic/ComponentOnly/main/ComponentOnly.cpp](examples/Basic/ComponentOnly/main/ComponentOnly.cpp)
- [examples/Basic/SelfUpdate/SelfUpdate.ino](examples/Basic/SelfUpdate/SelfUpdate.ino)
- [examples/Basic/SelfUpdate/main/SelfUpdate.cpp](examples/Basic/SelfUpdate/main/SelfUpdate.cpp)
- [examples/Basic/Simple/Simple.ino](examples/Basic/Simple/Simple.ino)
- [examples/Basic/Simple/main/Simple.cpp](examples/Basic/Simple/main/Simple.cpp)
- [platformio.ini](platformio.ini)

</details>



This page provides a minimal working example demonstrating how to use M5UnitUnified with the standard manager pattern. We will walk through the `Simple` example using `UnitCO2` to read CO2, temperature, and humidity measurements over I2C.

For installation instructions, see [Installation](#2.1). For detailed documentation of the standard manager pattern, see [Simple Pattern](#5.1). For alternative integration approaches, see [Component-Only Pattern](#5.2) and [Self-Update Pattern](#5.3).

## Example Overview

The `Simple` example demonstrates the most straightforward usage pattern: the `m5::unit::UnitUnified` manager coordinates multiple units, calling their `update()` methods automatically. This pattern is recommended for applications with multiple units or when you want centralized lifecycle management.

The example performs these steps:
1. Initialize the M5Stack device and I2C bus (`Wire`)
2. Create a unit instance (`UnitCO2`)
3. Register the unit with `UnitUnified` manager
4. Poll for sensor updates in the main loop

Sources: [examples/Basic/Simple/main/Simple.cpp:1-43](), [README.md:46-81]()

## Complete Code Walkthrough

### Includes and Global Declarations

```cpp
#include <M5Unified.h>
#include <M5UnitUnified.h>
#include <M5UnitUnifiedENV.h>  // *1 Include the header of the unit to be used

m5::unit::UnitUnified Units;
m5::unit::UnitCO2 unit;  // *2 Instance of the unit
```

**Key entities:**
- `M5Unified.h` - Provides the `M5` global object for hardware initialization
- `M5UnitUnified.h` - Core library header defining `m5::unit::UnitUnified` manager class
- `M5UnitUnifiedENV.h` - Unit-specific header defining `m5::unit::UnitCO2` component class
- `Units` - Global instance of `m5::unit::UnitUnified` manager
- `unit` - Global instance of the specific unit component

Sources: [examples/Basic/Simple/main/Simple.cpp:10-15]()

### Setup Phase

```cpp
void setup()
{
    M5.begin();

    auto pin_num_sda = M5.getPin(m5::pin_name_t::port_a_sda);
    auto pin_num_scl = M5.getPin(m5::pin_name_t::port_a_scl);
    M5_LOGI("getPin: SDA:%u SCL:%u", pin_num_sda, pin_num_scl);
    Wire.begin(pin_num_sda, pin_num_scl, 400 * 1000U);

    M5.Display.clear(TFT_DARKGREEN);
    if (!Units.add(unit, Wire)  // Add unit to UnitUnified manager
        || !Units.begin()) {    // Begin each unit
        M5_LOGE("Failed to add/begin");
        M5.Display.clear(TFT_RED);
    }
}
```

**Initialization sequence:**

1. **`M5.begin()`** - Initializes the M5Stack hardware (display, buttons, power management)

2. **Pin resolution** - Uses `M5.getPin()` to retrieve platform-specific SDA/SCL pins for Port A. This ensures portability across different M5Stack devices.

3. **`Wire.begin()`** - Configures the I2C bus at 400kHz with the resolved pins

4. **`Units.add(unit, Wire)`** - Registers the `unit` component with the manager and assigns the `Wire` object as its communication adapter. Returns `false` if registration fails.

5. **`Units.begin()`** - Calls `begin()` on all registered components. For `UnitCO2`, this initiates communication with the SCD40/41 sensor and starts periodic measurements.

The display is cleared to dark green on success, red on failure.

Sources: [examples/Basic/Simple/main/Simple.cpp:17-32]()

### Main Loop Phase

```cpp
void loop()
{
    M5.update();
    Units.update();
    if (unit.updated()) {
        // *3 Obtaining unit-specific measurements
        M5_LOGI("CO2:%u Temp:%f Hum:%f", unit.co2(), unit.temperature(), unit.humidity());
    }
}
```

**Execution flow:**

1. **`M5.update()`** - Updates M5Stack hardware state (button presses, power events)

2. **`Units.update()`** - Iterates through all registered components and calls their `update()` method. For `UnitCO2`, this checks if new sensor data is available and reads it.

3. **`unit.updated()`** - Returns `true` if new data was retrieved during the most recent `update()` call. This prevents logging stale data.

4. **Data accessors** - `unit.co2()`, `unit.temperature()`, `unit.humidity()` retrieve the cached measurement values.

Sources: [examples/Basic/Simple/main/Simple.cpp:34-42]()

## Execution Flow Diagram

```mermaid
sequenceDiagram
    participant App as "Application Code"
    participant M5 as "M5 Object"
    participant Units as "UnitUnified Manager"
    participant Unit as "UnitCO2 Component"
    participant Wire as "Wire (TwoWire)"
    participant Adapter as "AdapterI2C"
    participant Sensor as "SCD40/41 Hardware"

    Note over App,Sensor: Setup Phase
    App->>M5: M5.begin()
    M5-->>App: Hardware initialized
    
    App->>M5: M5.getPin(port_a_sda/scl)
    M5-->>App: Pin numbers
    
    App->>Wire: Wire.begin(sda, scl, 400kHz)
    Wire-->>App: I2C bus ready
    
    App->>Units: Units.add(unit, Wire)
    Units->>Unit: assign(Wire)
    Unit->>Adapter: Create AdapterI2C(Wire)
    Adapter-->>Unit: Adapter ready
    Unit-->>Units: Component registered
    
    App->>Units: Units.begin()
    Units->>Unit: begin()
    Unit->>Adapter: writeWithTransaction(...)
    Adapter->>Wire: beginTransmission/write/endTransmission
    Wire->>Sensor: Start periodic measurement
    Sensor-->>Wire: ACK
    Wire-->>Adapter: Success
    Adapter-->>Unit: Success
    Unit-->>Units: Initialization complete
    
    Note over App,Sensor: Loop Phase (repeated)
    App->>M5: M5.update()
    
    App->>Units: Units.update()
    Units->>Unit: update()
    Unit->>Adapter: readWithTransaction(...)
    Adapter->>Wire: beginTransmission/write/requestFrom/read
    Wire->>Sensor: Read measurement
    Sensor-->>Wire: CO2/Temp/Humidity data
    Wire-->>Adapter: Raw bytes
    Adapter-->>Unit: Raw bytes
    Unit->>Unit: Parse data, set _updated flag
    Unit-->>Units: Update complete
    
    App->>Unit: unit.updated()
    Unit-->>App: true (if new data)
    
    App->>Unit: unit.co2()
    Unit-->>App: CO2 value (uint16_t)
    
    App->>Unit: unit.temperature()
    Unit-->>App: Temperature (float)
    
    App->>Unit: unit.humidity()
    Unit-->>App: Humidity (float)
```

Sources: [examples/Basic/Simple/main/Simple.cpp:1-43](), README.md:46-81]()

## Key Component Relationships

```mermaid
graph TB
    subgraph "Application Layer"
        SimpleApp["Simple.cpp<br/>setup() / loop()"]
    end
    
    subgraph "M5UnitUnified Public API"
        UnitUnified["m5::unit::UnitUnified<br/>Manager Class<br/>━━━━━━━━━━━━<br/>add()<br/>begin()<br/>update()"]
        
        UnitCO2["m5::unit::UnitCO2<br/>Component Class<br/>━━━━━━━━━━━━<br/>updated()<br/>co2()<br/>temperature()<br/>humidity()"]
    end
    
    subgraph "Adapter Layer"
        AdapterI2C["m5::unit::AdapterI2C<br/>Communication Adapter<br/>━━━━━━━━━━━━<br/>WireImpl or BusImpl<br/>readWithTransaction()<br/>writeWithTransaction()"]
    end
    
    subgraph "Hardware Layer"
        WireClass["TwoWire (Wire)<br/>Arduino I2C Library<br/>━━━━━━━━━━━━<br/>begin()<br/>beginTransmission()<br/>write() / read()"]
    end
    
    SimpleApp -->|"1. add(unit, Wire)"| UnitUnified
    SimpleApp -->|"2. begin()"| UnitUnified
    SimpleApp -->|"3. update()"| UnitUnified
    SimpleApp -->|"4. updated()/co2()/etc"| UnitCO2
    
    UnitUnified -->|"manages"| UnitCO2
    UnitUnified -->|"calls begin()"| UnitCO2
    UnitUnified -->|"calls update()"| UnitCO2
    
    UnitCO2 -->|"owns via shared_ptr"| AdapterI2C
    AdapterI2C -->|"wraps"| WireClass
    
    style UnitUnified fill:#f9f9f9,stroke:#333,stroke-width:2px
    style UnitCO2 fill:#f9f9f9,stroke:#333,stroke-width:2px
```

Sources: [examples/Basic/Simple/main/Simple.cpp:1-43]()

## Key Concepts

### Manager-Managed Lifecycle

The `UnitUnified` manager controls component lifecycle through three phases:

| Phase | Method | Description |
|-------|--------|-------------|
| **Registration** | `Units.add(unit, Wire)` | Associates component with manager and assigns adapter |
| **Initialization** | `Units.begin()` | Calls `begin()` on all registered components sequentially |
| **Operation** | `Units.update()` | Calls `update()` on all registered components each loop iteration |

This pattern centralizes error handling and ensures consistent initialization order when using multiple units. See [UnitUnified API](#9.2) for complete method documentation.

Sources: [examples/Basic/Simple/main/Simple.cpp:27-28](), [examples/Basic/Simple/main/Simple.cpp:37]()

### Data Freshness Indicator

The `unit.updated()` method returns `true` only when `update()` has retrieved new data from the sensor. This prevents repeated logging of stale values:

```cpp
Units.update();  // May or may not retrieve new data
if (unit.updated()) {
    // New data available - safe to log/process
}
```

For `UnitCO2`, the SCD40/41 sensor provides new measurements approximately every 5 seconds. Calling `updated()` between measurements returns `false`.

Sources: [examples/Basic/Simple/main/Simple.cpp:38-41]()

### Adapter Assignment

The `Units.add(unit, Wire)` call internally creates an `AdapterI2C` wrapper around the `Wire` object and assigns it to the unit via `shared_ptr`. This abstraction enables:

- Multiple units to share the same I2C bus
- Transparent switching between `TwoWire` (Arduino) and `m5::hal::bus::Bus` (M5HAL) backends
- Parent-child hierarchies where children inherit the parent's adapter

See [Adapter Pattern](#3.3) for detailed architecture and [I2C Communication](#4.1) for protocol specifics.

Sources: [examples/Basic/Simple/main/Simple.cpp:27]()

## Adapting to Other Units

The example structure remains identical for different units—only three elements change:

| Element | UnitCO2 | UnitSHT30 | UnitTOF |
|---------|---------|-----------|---------|
| **Include** | `#include <M5UnitUnifiedENV.h>` | `#include <M5UnitUnifiedENV.h>` | `#include <M5UnitUnifiedTOF.h>` |
| **Type** | `m5::unit::UnitCO2 unit;` | `m5::unit::UnitSHT30 unit;` | `m5::unit::UnitTOF unit;` |
| **Accessors** | `unit.co2()` `unit.temperature()` | `unit.temperature()` `unit.humidity()` | `unit.distance()` |

The setup and loop structure remains unchanged. For units using GPIO, UART, or SPI instead of I2C, see the communication-specific examples in [README.md:84-214]().

Sources: [examples/Basic/Simple/main/Simple.cpp:8](), [README.md:50]()

## Alternative Patterns

The `Simple` example uses the standard manager pattern. M5UnitUnified supports two alternative approaches:

**Component-Only Pattern** ([ComponentOnly](#5.2)) - Direct component control without `UnitUnified` manager:
```cpp
unit.assign(Wire);  // Assign adapter directly
unit.begin();       // Initialize component
unit.update();      // Manual update call in loop
```
Suitable for single-unit applications where centralized management adds unnecessary overhead.

**Self-Update Pattern** ([SelfUpdate](#5.3)) - Asynchronous updates via FreeRTOS task:
```cpp
auto ccfg = unit.component_config();
ccfg.self_update = true;  // Disable manager updates
unit.component_config(ccfg);
xTaskCreate(update_task, ...);  // Dedicated task calls unit.update()
```
Required for real-time applications where blocking in the main loop is unacceptable.

See [Usage Patterns](#5) for detailed comparison and guidelines.

Sources: [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42](), [examples/Basic/SelfUpdate/main/SelfUpdate.cpp:1-64](), [README.md:216-219]()

## Build Configuration

The `Simple` example is built across 14 M5Stack boards through PlatformIO environments. Each environment inherits from a board-specific configuration and the `option_release` build type:

```ini
[env:Simple_Core]
extends=Core, option_release, example
build_src_filter = +<*> -<.git/> -<.svn/> +<../examples/Basic/Simple>
```

The `example` section defines unit-specific dependencies:
```ini
[example]
lib_deps=${env.lib_deps}
  m5stack/M5Unit-ENV
```

For CO2 measurements, only `M5Unit-ENV` is required. The `lib_deps` inheritance automatically pulls `M5UnitUnified`, `M5Unified`, and `M5Utility` as transitive dependencies.

See [Build System](#6) for complete configuration details and [Supported Devices](#6.2) for the full board matrix.

Sources: [platformio.ini:159-218]()

## Next Steps

After running the `Simple` example successfully:

1. **Multiple Units** - Add additional units by creating more instances and calling `Units.add()` for each. See [Multiple Units Demo](#5.4).

2. **Hub Topology** - For applications with >4 units, use `UnitPaHub` to multiplex I2C channels. See [Parent-Child Hierarchies](#3.4).

3. **Custom Update Logic** - Implement periodic measurements or filtering by subclassing `Component`. See [Periodic Measurement](#10.1).

4. **Production Deployment** - Review logging configuration in [Build Options](#6.3) and error handling patterns in [Component API](#9.1).
