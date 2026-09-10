M5UnitUnified Library Architecture

# Library Architecture

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [library.json](library.json)
- [library.properties](library.properties)
- [platformio.ini](platformio.ini)
- [src/M5UnitComponent.cpp](src/M5UnitComponent.cpp)
- [src/M5UnitComponent.hpp](src/M5UnitComponent.hpp)
- [src/M5UnitUnified.cpp](src/M5UnitUnified.cpp)
- [src/M5UnitUnified.hpp](src/M5UnitUnified.hpp)
- [src/m5_unit_component/adapter.hpp](src/m5_unit_component/adapter.hpp)
- [src/m5_unit_component/adapter_base.hpp](src/m5_unit_component/adapter_base.hpp)
- [src/m5_unit_component/adapter_gpio_v1.hpp](src/m5_unit_component/adapter_gpio_v1.hpp)
- [src/m5_unit_component/adapter_i2c.cpp](src/m5_unit_component/adapter_i2c.cpp)
- [src/m5_unit_component/adapter_i2c.hpp](src/m5_unit_component/adapter_i2c.hpp)
- [src/m5_unit_component/adapter_spi.cpp](src/m5_unit_component/adapter_spi.cpp)
- [src/m5_unit_component/adapter_spi.hpp](src/m5_unit_component/adapter_spi.hpp)
- [src/m5_unit_component/types.hpp](src/m5_unit_component/types.hpp)

</details>



This document describes the layered architecture of M5UnitUnified, explaining how the Component system, adapters, hardware abstraction, and build infrastructure work together to provide unified handling of M5Stack units. For usage patterns and integration approaches, see [Usage Patterns](#5). For details about specific components and their APIs, see [Core Architecture](#3).

## Architectural Overview

M5UnitUnified employs a five-layer architecture that separates concerns and enables flexible hardware communication across 40+ M5Stack units and 14 device platforms. Each layer abstracts implementation details from the layers above it.

```mermaid
graph TB
    subgraph Layer1["Layer 1: Public API"]
        API["M5UnitUnified.h<br/>M5UnitComponent.hpp<br/>Public Headers"]
    end
    
    subgraph Layer2["Layer 2: Core Abstraction"]
        COMPONENT["m5::unit::Component<br/>Base class for all units"]
        UNIFIED["m5::unit::UnitUnified<br/>Component lifecycle manager"]
        COMPONENT -.manages.-> UNIFIED
    end
    
    subgraph Layer3["Layer 3: Communication Adapters"]
        ADAPTER_BASE["m5::unit::Adapter<br/>Abstract adapter interface"]
        ADAPTER_I2C["AdapterI2C<br/>WireImpl / BusImpl"]
        ADAPTER_GPIO["AdapterGPIO<br/>GPIOImplV1 / GPIOImplV2"]
        ADAPTER_UART["AdapterUART<br/>UARTImpl"]
        ADAPTER_SPI["AdapterSPI<br/>SPIClassImpl"]
        
        ADAPTER_BASE --> ADAPTER_I2C
        ADAPTER_BASE --> ADAPTER_GPIO
        ADAPTER_BASE --> ADAPTER_UART
        ADAPTER_BASE --> ADAPTER_SPI
    end
    
    subgraph Layer4["Layer 4: Hardware Abstraction"]
        ARDUINO["Arduino Libraries<br/>TwoWire, HardwareSerial, SPIClass"]
        M5HAL["m5::hal::bus::Bus<br/>M5HAL abstraction"]
        ESPIDF["ESP-IDF APIs<br/>RMT, GPIO, ADC drivers"]
    end
    
    subgraph Layer5["Layer 5: Build Infrastructure"]
        PIO["platformio.ini<br/>14 board configs<br/>45 build environments"]
        CI["CI/CD Workflows<br/>clang-format, Arduino Lint"]
    end
    
    API --> COMPONENT
    API --> UNIFIED
    COMPONENT -.owns via shared_ptr.-> ADAPTER_BASE
    ADAPTER_I2C --> ARDUINO
    ADAPTER_I2C --> M5HAL
    ADAPTER_GPIO --> ESPIDF
    ADAPTER_UART --> ARDUINO
    ADAPTER_SPI --> ARDUINO
    PIO -.builds.-> COMPONENT
    CI -.validates.-> PIO
    
    style Layer1 fill:#f9f9f9,stroke:#333,stroke-width:2px
    style Layer2 fill:#f9f9f9,stroke:#333,stroke-width:2px
    style Layer3 fill:#f9f9f9,stroke:#333,stroke-width:2px
    style Layer4 fill:#f9f9f9,stroke:#333,stroke-width:2px
    style Layer5 fill:#f9f9f9,stroke:#333,stroke-width:2px
```

**Sources:** [src/M5UnitUnified.hpp](), [src/M5UnitComponent.hpp](), [src/m5_unit_component/adapter.hpp](), [platformio.ini]()

| Layer | Primary Purpose | Key Classes/Files |
|-------|----------------|-------------------|
| Public API | Entry point for applications | `M5UnitUnified.h`, `M5UnitComponent.hpp` |
| Core Abstraction | Component lifecycle and hierarchy | `m5::unit::Component`, `m5::unit::UnitUnified` |
| Communication Adapters | Protocol abstraction via Pimpl pattern | `Adapter`, `AdapterI2C`, `AdapterGPIO`, `AdapterUART`, `AdapterSPI` |
| Hardware Abstraction | Platform-specific implementations | Arduino libraries, M5HAL, ESP-IDF |
| Build Infrastructure | Multi-platform support | `platformio.ini`, GitHub Actions workflows |

## Layer 1: Public API

The public API layer provides a unified interface for all M5Stack units through two main headers that users include in their applications.

### Core Headers

```mermaid
graph LR
    USER["User Application"]
    
    MAIN_HEADER["M5UnitUnified.h<br/>Main include"]
    COMPONENT_HEADER["M5UnitComponent.hpp<br/>Component interface"]
    
    UNIT_HEADERS["Unit-specific headers<br/>M5UnitUnifiedENV.h<br/>M5UnitUnifiedGESTURE.h<br/>etc."]
    
    USER --> MAIN_HEADER
    USER --> UNIT_HEADERS
    MAIN_HEADER --> COMPONENT_HEADER
    UNIT_HEADERS --> COMPONENT_HEADER
```

**Sources:** [README.md:46-81](), [library.json:24]()

The API surface is intentionally minimal:
- **Component API**: `begin()`, `update()`, `assign()` methods for lifecycle management
- **UnitUnified API**: `add()`, `begin()`, `update()` methods for centralized management
- **Adapter abstraction**: Hidden from users via Pimpl pattern

Applications interact with concrete unit classes (e.g., `m5::unit::UnitCO2`, `m5::unit::UnitHEART`) which derive from `Component` and expose unit-specific measurement accessors.

## Layer 2: Core Abstraction

This layer implements the Component pattern, providing lifecycle management and parent-child hierarchies for all units.

### Component Base Class

The `m5::unit::Component` class [src/M5UnitComponent.hpp:37-588]() serves as the abstract base for all 40+ unit implementations.

```mermaid
graph TB
    COMPONENT["m5::unit::Component"]
    
    subgraph CoreMembers["Core Members"]
        ADDR["uint8_t _addr<br/>I2C address"]
        ADAPTER["shared_ptr&lt;Adapter&gt; _adapter<br/>Communication interface"]
        CFG["component_config_t _component_cfg<br/>stored_size, self_update, etc"]
        ORDER["uint32_t _order<br/>Registration order"]
    end
    
    subgraph Hierarchy["Parent-Child Hierarchy"]
        PARENT["Component* _parent"]
        NEXT["Component* _next<br/>Sibling linked list"]
        PREV["Component* _prev"]
        CHILD["Component* _child<br/>First child"]
    end
    
    subgraph Lifecycle["Lifecycle Methods"]
        BEGIN["virtual bool begin()"]
        UPDATE["virtual void update()"]
        ASSIGN["virtual bool assign()"]
    end
    
    COMPONENT --> CoreMembers
    COMPONENT --> Hierarchy
    COMPONENT --> Lifecycle
```

**Sources:** [src/M5UnitComponent.hpp:37-588](), [src/M5UnitComponent.cpp:24-26]()

Key architectural decisions:

1. **Shared Adapter Ownership**: Components use `std::shared_ptr<Adapter>` [src/M5UnitComponent.hpp:573](), enabling adapter sharing in hub scenarios (e.g., `UnitPaHub` with multiple child units).

2. **Parent-Child Topology**: Components maintain a linked list of siblings via `_prev`/`_next` pointers [src/M5UnitComponent.hpp:582-585](), allowing units to be daisy-chained through hubs.

3. **Periodic Measurement Interface**: The CRTP-based `PeriodicMeasurementAdapter` [src/M5UnitComponent.hpp:607-687]() provides a common interface for units that accumulate measurement data.

### UnitUnified Manager

The `m5::unit::UnitUnified` class [src/M5UnitUnified.hpp:49-126]() orchestrates component registration and updates.

```mermaid
graph TB
    UNIFIED["m5::unit::UnitUnified"]
    
    UNITS_VEC["vector&lt;Component*&gt; _units<br/>Registered components"]
    REG_COUNT["static uint32_t _registerCount<br/>Global registration counter"]
    
    subgraph AddMethods["add() Overloads"]
        ADD_I2C["add(Component&, TwoWire&)"]
        ADD_GPIO["add(Component&, rx_pin, tx_pin)"]
        ADD_UART["add(Component&, HardwareSerial&)"]
        ADD_SPI["add(Component&, SPIClass&, SPISettings&)"]
        ADD_BUS["add(Component&, m5::hal::bus::Bus*)"]
    end
    
    ADD_CHILDREN["bool add_children(Component&)<br/>Recursively registers children"]
    BEGIN["bool begin()<br/>Calls begin() on all units"]
    UPDATE["void update(bool force)<br/>Calls update() on non-self-updating units"]
    
    UNIFIED --> UNITS_VEC
    UNIFIED --> REG_COUNT
    UNIFIED --> AddMethods
    AddMethods --> ADD_CHILDREN
    UNIFIED --> BEGIN
    UNIFIED --> UPDATE
```

**Sources:** [src/M5UnitUnified.hpp:49-126](), [src/M5UnitUnified.cpp:16-189]()

Registration flow [src/M5UnitUnified.cpp:118-141]():
1. Parent component added via `add()` → adapter assigned → `_order` incremented → added to `_units` vector
2. `add_children()` called → recursively processes child components
3. Children share parent's adapter via `ensure_adapter()` [src/M5UnitComponent.hpp:526-529]()
4. Each child receives incremented `_order` and is appended to `_units`

## Layer 3: Communication Adapter Layer

The adapter layer abstracts I2C, GPIO, UART, and SPI communication using the Pimpl idiom, enabling dual implementations (Arduino-native and M5HAL) without exposing details to component classes.

### Adapter Architecture

```mermaid
graph TB
    ADAPTER_BASE["m5::unit::Adapter"]
    
    IMPL_BASE["Adapter::Impl<br/>Virtual interface"]
    IMPL_PTR["unique_ptr&lt;Impl&gt; _impl<br/>Pimpl pointer"]
    TYPE_ENUM["enum Type { Unknown, I2C, GPIO, UART, SPI }"]
    
    subgraph I2CAdapters["I2C Implementations"]
        I2C_BASE["AdapterI2C::I2CImpl<br/>Common base"]
        WIRE_IMPL["AdapterI2C::WireImpl<br/>TwoWire* _wire<br/>Arduino backend"]
        BUS_IMPL["AdapterI2C::BusImpl<br/>m5::hal::bus::Bus* _bus<br/>M5HAL backend"]
        
        I2C_BASE --> WIRE_IMPL
        I2C_BASE --> BUS_IMPL
    end
    
    subgraph GPIOAdapters["GPIO Implementations"]
        GPIO_IMPL_V1["AdapterGPIO using GPIOImplV1<br/>RMT v1 API<br/>rmt_config, rmt_write_items"]
        GPIO_IMPL_V2["AdapterGPIO using GPIOImplV2<br/>RMT v2 API<br/>rmt_new_*_channel"]
    end
    
    subgraph OtherAdapters["UART/SPI Implementations"]
        UART_IMPL["AdapterUART::UARTImpl<br/>HardwareSerial*"]
        SPI_IMPL["AdapterSPI::SPIClassImpl<br/>SPIClass*<br/>SPISettings"]
    end
    
    ADAPTER_BASE --> IMPL_PTR
    ADAPTER_BASE --> TYPE_ENUM
    IMPL_PTR --> IMPL_BASE
    
    IMPL_BASE -.derived.-> I2C_BASE
    IMPL_BASE -.derived.-> GPIO_IMPL_V1
    IMPL_BASE -.derived.-> GPIO_IMPL_V2
    IMPL_BASE -.derived.-> UART_IMPL
    IMPL_BASE -.derived.-> SPI_IMPL
```

**Sources:** [src/m5_unit_component/adapter_base.hpp:25-253](), [src/m5_unit_component/adapter_i2c.hpp:25-247](), [src/m5_unit_component/adapter.hpp:11-26]()

### Adapter Implementations by Protocol

| Protocol | Adapter Class | Implementation Classes | Hardware Backend |
|----------|--------------|------------------------|------------------|
| I2C | `AdapterI2C` | `WireImpl`, `BusImpl` | Arduino `TwoWire`, M5HAL `Bus` |
| GPIO | `AdapterGPIO` | `GPIOImplV1`, `GPIOImplV2` | ESP-IDF RMT v1/v2 |
| UART | `AdapterUART` | `UARTImpl` | Arduino `HardwareSerial` |
| SPI | `AdapterSPI` | `SPIClassImpl` | Arduino `SPIClass` |

The Pimpl pattern [src/m5_unit_component/adapter_base.hpp:35-116]() provides:
- **Binary compatibility**: Changing implementation details doesn't affect component ABI
- **Dual backend support**: Same `AdapterI2C` interface supports both TwoWire and M5HAL
- **Ownership semantics**: `std::unique_ptr<Impl>` manages implementation lifetime

### I2C Adapter Implementation

The I2C adapter demonstrates the dual-backend architecture:

```mermaid
graph LR
    COMPONENT["Component::readRegister()"]
    
    ADAPTER_I2C["AdapterI2C"]
    
    I2C_IMPL["I2CImpl interface<br/>readWithTransaction()<br/>writeWithTransaction()"]
    
    subgraph WireBackend["Arduino Wire Backend"]
        WIRE_IMPL["WireImpl"]
        WIRE_API["TwoWire::beginTransmission()<br/>TwoWire::write()<br/>TwoWire::endTransmission()<br/>TwoWire::requestFrom()"]
    end
    
    subgraph BusBackend["M5HAL Bus Backend"]
        BUS_IMPL["BusImpl"]
        BUS_API["Bus::beginAccess()<br/>Transaction::startRead/Write()<br/>Transaction::read/write()<br/>Transaction::stop()"]
    end
    
    COMPONENT --> ADAPTER_I2C
    ADAPTER_I2C --> I2C_IMPL
    I2C_IMPL -.implements.-> WIRE_IMPL
    I2C_IMPL -.implements.-> BUS_IMPL
    WIRE_IMPL --> WIRE_API
    BUS_IMPL --> BUS_API
```

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:64-172](), [src/m5_unit_component/adapter_i2c.cpp:176-319]()

Key differences:
- **WireImpl** [src/m5_unit_component/adapter_i2c.cpp:65-172](): Uses Arduino `TwoWire::beginTransmission()` / `endTransmission()` pattern
- **BusImpl** [src/m5_unit_component/adapter_i2c.cpp:176-319](): Uses M5HAL's monadic transaction API with `Expected<T, error_t>` return types

Both implementations satisfy the same `I2CImpl` interface [src/m5_unit_component/adapter_i2c.hpp:27-97](), allowing components to be hardware-agnostic.

### GPIO Adapter and RMT Version Handling

The GPIO adapter conditionally compiles different implementations based on ESP-IDF version:

```mermaid
graph TB
    ADAPTER_GPIO["AdapterGPIO"]
    
    VERSION_CHECK["Compile-time check:<br/>M5_UNIT_UNIFIED_USING_RMT_V2"]
    
    subgraph V1["RMT v1 Implementation"]
        V1_HEADER["adapter_gpio_v1.hpp"]
        V1_IMPL["GPIOImplV1<br/>rmt_config_t<br/>rmt_channel_t channels<br/>RingBuffer for RX"]
        V1_API["rmt_config()<br/>rmt_driver_install()<br/>rmt_write_items()<br/>rmt_rx_start()"]
    end
    
    subgraph V2["RMT v2 Implementation"]
        V2_HEADER["adapter_gpio_v2.hpp"]
        V2_IMPL["GPIOImplV2<br/>rmt_channel_handle_t<br/>rmt_encoder_handle_t<br/>Task-based RX"]
        V2_API["rmt_new_tx/rx_channel()<br/>rmt_transmit()<br/>rmt_receive()"]
    end
    
    ADAPTER_GPIO --> VERSION_CHECK
    VERSION_CHECK -->|"#if defined"| V2
    VERSION_CHECK -->|"#else"| V1
    
    V1 --> V1_HEADER
    V1_HEADER --> V1_IMPL
    V1_IMPL --> V1_API
    
    V2 --> V2_HEADER
    V2_HEADER --> V2_IMPL
    V2_IMPL --> V2_API
```

**Sources:** [src/m5_unit_component/adapter.hpp:14-24](), [src/m5_unit_component/adapter_gpio_v1.hpp:11-37](), [src/m5_unit_component/identify_functions.hpp]()

The version check [src/m5_unit_component/adapter.hpp:17-21]() selects the appropriate implementation:
- **RMT v1** (older ESP-IDF): Manual channel management, ring buffers
- **RMT v2** (ESP-IDF 5.0+): Automatic resource management, DMA support

This enables the library to support both legacy and modern ESP32 variants without code duplication.

## Layer 4: Hardware Abstraction

This layer provides the actual hardware communication implementations, bridging adapters to platform-specific APIs.

### Hardware Backend Mapping

```mermaid
graph TB
    subgraph Adapters["Layer 3: Adapters"]
        ADAPTER_I2C["AdapterI2C"]
        ADAPTER_GPIO["AdapterGPIO"]
        ADAPTER_UART["AdapterUART"]
        ADAPTER_SPI["AdapterSPI"]
    end
    
    subgraph Arduino["Arduino Framework"]
        TWOWIRE["TwoWire class<br/>Wire.begin()<br/>Wire.beginTransmission()"]
        SERIAL["HardwareSerial class<br/>Serial.begin()<br/>Serial.read/write()"]
        SPI_CLASS["SPIClass<br/>SPI.begin()<br/>SPI.beginTransaction()"]
    end
    
    subgraph M5HAL["M5HAL Library"]
        BUS["m5::hal::bus::Bus<br/>I2CMasterAccessConfig<br/>Transaction API"]
    end
    
    subgraph ESPIDF["ESP-IDF"]
        RMT["RMT Driver<br/>driver/rmt.h<br/>driver/rmt_types.h"]
        GPIO_REG["GPIO Registers<br/>soc/gpio_struct.h"]
        ADC["ADC Oneshot<br/>esp_adc/adc_oneshot.h"]
    end
    
    ADAPTER_I2C --> TWOWIRE
    ADAPTER_I2C --> BUS
    ADAPTER_UART --> SERIAL
    ADAPTER_SPI --> SPI_CLASS
    ADAPTER_GPIO --> RMT
    ADAPTER_GPIO --> GPIO_REG
    ADAPTER_GPIO --> ADC
```

**Sources:** [library.json:13-16](), [README.md:221-231]()

### Dependencies

The library declares explicit dependencies in [library.json:13-16]():
- `m5stack/M5Utility` (>=0.0.9): Common utilities
- `m5stack/M5HAL` (*): Hardware abstraction layer

Platform-specific constraints [library.json:21-23]():
- **Framework**: `arduino` only (ESP-IDF support planned)
- **Platform**: `espressif32` (ESP32 family)

## Layer 5: Build Infrastructure

The build system supports 14 M5Stack boards with 45 distinct build environments through PlatformIO configuration inheritance.

### Configuration Hierarchy

```mermaid
graph TB
    ENV_BASE["[env]<br/>Common flags: -Wall -Wextra -Werror<br/>googletest framework<br/>lib_deps: M5Unified, M5Utility, M5HAL"]
    
    M5BASE["[m5base]<br/>platform: espressif32 @6.8.1<br/>framework: arduino<br/>monitor_speed: 115200<br/>upload_speed: 1500000"]
    
    subgraph Boards["14 Board Configurations"]
        CORE["[Core]<br/>board: m5stack-grey"]
        CORE2["[Core2]<br/>board: m5stack-core2"]
        CORES3["[CoreS3]<br/>board: m5stack-cores3"]
        ATOM["[AtomMatrix]<br/>board: m5stack-atom"]
        ATOMS3["[AtomS3]<br/>board: m5stack-atoms3"]
        NANOC6["[NanoC6]<br/>board: m5stack-nanoc6<br/>Custom board JSON"]
        OTHERS["Fire, StampS3, Dial<br/>StickCPlus, Paper, etc."]
    end
    
    subgraph Examples["45 Build Environments"]
        SIMPLE["Simple_* × 14 boards<br/>Standard manager pattern"]
        SELF["SelfUpdate_* × 14 boards<br/>Manual update pattern"]
        COMP["ComponentOnly_* × 14 boards<br/>No manager pattern"]
        MULTI["MultipleUnits_* × 3 boards<br/>Complex demo"]
    end
    
    ENV_BASE --> M5BASE
    M5BASE --> Boards
    Boards --> Examples
```

**Sources:** [platformio.ini:1-353]()

### Build Environment Matrix

The `platformio.ini` [platformio.ini:164-352]() generates build environments by combining:

| Dimension | Options | Count |
|-----------|---------|-------|
| Example | Simple, SelfUpdate, ComponentOnly, MultipleUnits | 4 |
| Board | Core, Core2, CoreS3, Fire, AtomMatrix, AtomS3, etc. | 14 |
| Build Option | option_release, option_log, option_debug, option_map | 4 |

Key patterns:
- **Inheritance**: Each environment extends a board config (e.g., `extends=Core, option_release, example`) [platformio.ini:165]()
- **Source filtering**: `build_src_filter` selects specific example directory [platformio.ini:166]()
- **Custom boards**: Three boards require custom JSON definitions in `./boards/` [platformio.ini:75,81,97]()

### Build Options

The library provides four build configurations [platformio.ini:126-157]():

| Option | Build Type | Log Level | Features |
|--------|-----------|-----------|----------|
| `option_release` | release | 3 (WARN) | Production builds |
| `option_log` | release | 5 (VERBOSE) | Debug logging |
| `option_debug` | debug | 5 (VERBOSE) | Debug + symbols |
| `option_map` | release | 0 (NONE) | Linker map generation |

## Layer Interaction Patterns

The layers interact through well-defined interfaces, with data flowing down through adapters and control flowing up through callbacks.

### Component Registration and Adapter Assignment

```mermaid
sequenceDiagram
    participant App as "Application"
    participant Units as "UnitUnified"
    participant Comp as "Component"
    participant Adapter as "Adapter"
    participant Wire as "TwoWire"
    
    App->>Units: add(component, Wire)
    Units->>Units: Check if registered
    Units->>Comp: assign(Wire)
    Comp->>Adapter: new AdapterI2C(Wire, addr, clock)
    Adapter->>Adapter: new WireImpl(Wire, addr, clock)
    Adapter-->>Comp: shared_ptr<Adapter>
    Comp-->>Units: true
    Units->>Comp: _order = ++_registerCount
    Units->>Units: _units.emplace_back(&component)
    Units->>Units: add_children(component)
    Note over Units,Comp: If component has children,<br/>recursively register them<br/>with shared adapter
    Units-->>App: true
```

**Sources:** [src/M5UnitUnified.cpp:41-58](), [src/M5UnitComponent.cpp:136-178]()

### Update Cycle with Channel Selection

Components in hub topologies must select their channel before I2C transactions:

```mermaid
sequenceDiagram
    participant Units as "UnitUnified"
    participant Child as "Child Component"
    participant Parent as "Parent (Hub)"
    participant Adapter as "Shared Adapter"
    
    Units->>Child: update()
    Child->>Child: selectChannel(channel)
    Child->>Parent: selectChannel(myChannel)
    Parent->>Parent: select_channel(ch)
    Note over Parent: Hub switches I2C mux<br/>to child's channel
    Parent-->>Child: OK
    Child->>Adapter: readWithTransaction(data, len)
    Adapter->>Adapter: TwoWire operations
    Adapter-->>Child: OK
    Child->>Child: _updated = true
```

**Sources:** [src/M5UnitComponent.cpp:180-194](), [src/M5UnitUnified.cpp:155-163]()

The `selectChannel()` method [src/M5UnitComponent.cpp:180-187]() propagates up the parent chain, ensuring each hub in the topology selects the correct channel path before the actual I2C transaction occurs.

### Cross-Layer Type Flow

Here's how types flow through the architecture when reading a sensor value:

```mermaid
graph TB
    APP["Application Layer<br/>unit.co2()"]
    
    COMPONENT["Component Layer<br/>m5::unit::UnitCO2::update()"]
    
    ADAPTER["Adapter Layer<br/>AdapterI2C::readWithTransaction()"]
    
    IMPL["Implementation Layer<br/>WireImpl::readWithTransaction()"]
    
    ARDUINO["Arduino Layer<br/>TwoWire::requestFrom()<br/>TwoWire::read()"]
    
    ESPIDF["ESP-IDF Layer<br/>i2c_master_read_byte()"]
    
    APP --> COMPONENT
    COMPONENT -->|"uint8_t* buf, size_t len"| ADAPTER
    ADAPTER -->|"uint8_t* data, size_t len"| IMPL
    IMPL -->|"addr, quantity"| ARDUINO
    ARDUINO -->|"i2c_cmd_handle_t"| ESPIDF
    
    ESPIDF -.->|"bytes"| ARDUINO
    ARDUINO -.->|"uint8_t values"| IMPL
    IMPL -.->|"m5::hal::error::error_t"| ADAPTER
    ADAPTER -.->|"m5::hal::error::error_t"| COMPONENT
    COMPONENT -.->|"uint16_t co2_ppm"| APP
```

**Sources:** [src/M5UnitComponent.cpp:189-194](), [src/m5_unit_component/adapter_base.hpp:157-160](), [src/m5_unit_component/adapter_i2c.cpp:87-98]()

The error handling strategy uses M5HAL's `error_t` enum at adapter boundaries [src/m5_unit_component/adapter_base.hpp:44-65](), converting Arduino return codes to standardized error values [src/m5_unit_component/adapter_i2c.cpp:95-96]().
