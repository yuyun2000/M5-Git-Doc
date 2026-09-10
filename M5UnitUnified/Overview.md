M5UnitUnified Overview

# Overview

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



M5UnitUnified is a library for unified handling of various M5Stack unit products. It provides a consistent API and communication abstraction layer that enables applications to interact with 40+ different M5Stack sensor and I/O modules through a common interface, regardless of their underlying communication protocol.

**Scope**: This page introduces the library's purpose, architecture, and core abstractions. For detailed information about specific subsystems, see [Library Architecture](#1.1) and [Supported Unit Types](#1.2). For installation and usage instructions, see [Getting Started](#2).

**Sources**: [library.json:1-31](), [library.properties:1-12](), [README.md:1-25]()

## Library Goals

M5UnitUnified addresses three fundamental challenges when working with M5Stack units:

### Unified APIs
Each M5Stack unit's standalone library implements its own API design. M5UnitUnified standardizes the basic lifecycle and data access patterns through the `m5::unit::Component` base class, enabling all units to be handled uniformly with methods like `begin()`, `update()`, and `updated()`.

### Unified Connections
Individual unit libraries require different communication setup procedures and assumptions. M5UnitUnified abstracts I2C (`TwoWire`), GPIO, UART (`HardwareSerial`), and SPI communication through a common `m5::unit::Adapter` interface, with planned integration with M5HAL (Hardware Abstraction Layer) for future hardware abstraction.

### Unified Licensing
External libraries for individual units use mixed licenses. M5UnitUnified and all related unit libraries are distributed under the MIT license.

**Sources**: [README.md:11-23](), [src/M5UnitComponent.hpp:1-10]()

## Core Architecture

The library implements a layered architecture with four primary layers:

```mermaid
graph TB
    subgraph "Application Layer"
        APP["Application Code<br/>setup() / loop()"]
    end
    
    subgraph "Management Layer"
        UNIFIED["m5::unit::UnitUnified<br/>Component Registration<br/>Lifecycle Management<br/>Centralized Updates"]
    end
    
    subgraph "Component Layer"
        COMPONENT["m5::unit::Component<br/>Base Class<br/>Lifecycle: begin() update()<br/>Parent-Child Hierarchy<br/>Periodic Measurement"]
        
        UNITS["Concrete Unit Implementations<br/>UnitCO2, UnitHEART, UnitSCD40<br/>UnitPaHub, UnitENV3, etc.<br/>40+ Units"]
    end
    
    subgraph "Adapter Layer"
        ADAPTER["m5::unit::Adapter<br/>Abstract Interface<br/>Pimpl Pattern"]
        
        I2C["AdapterI2C<br/>WireImpl<br/>BusImpl"]
        GPIO["AdapterGPIO<br/>RMT v1/v2"]
        UART["AdapterUART<br/>HardwareSerial"]
        SPI["AdapterSPI<br/>SPIClass"]
    end
    
    subgraph "Hardware Layer"
        HW["Arduino Libraries<br/>TwoWire, HardwareSerial, SPIClass<br/>M5HAL Bus<br/>ESP-IDF RMT/GPIO"]
    end
    
    APP --> UNIFIED
    UNIFIED --> COMPONENT
    COMPONENT --> UNITS
    COMPONENT --> ADAPTER
    ADAPTER --> I2C
    ADAPTER --> GPIO
    ADAPTER --> UART
    ADAPTER --> SPI
    I2C --> HW
    GPIO --> HW
    UART --> HW
    SPI --> HW
```

**Diagram: Four-Layer Architecture**

**Sources**: [src/M5UnitComponent.hpp:33-589](), [src/M5UnitUnified.hpp:44-130](), [src/m5_unit_component/adapter_base.hpp:21-253]()

### Component System

The `m5::unit::Component` class serves as the base for all unit implementations. It defines the common lifecycle and provides infrastructure for parent-child relationships, periodic measurements, and adapter management.

```mermaid
classDiagram
    class Component {
        <<abstract>>
        +component_config_t component_config()
        +bool begin()
        +void update(bool force)
        +const char* deviceName()
        +types::uid_t identifier()
        +types::attr_t attribute()
        +bool updated()
        +bool assign(TwoWire&)
        +bool assign(int8_t rx, int8_t tx)
        +bool assign(HardwareSerial&)
        +bool assign(SPIClass&, SPISettings&)
        +bool add(Component&, int16_t channel)
        -UnitUnified* _manager
        -shared_ptr~Adapter~ _adapter
        -Component* _parent
        -Component* _child
    }
    
    class UnitUnified {
        +bool add(Component&, TwoWire&)
        +bool add(Component&, int8_t rx, int8_t tx)
        +bool add(Component&, HardwareSerial&)
        +bool add(Component&, SPIClass&, SPISettings&)
        +bool begin()
        +void update(bool force)
        -vector~Component*~ _units
    }
    
    class UnitCO2 {
        +uint16_t co2()
        +float temperature()
        +float humidity()
    }
    
    class UnitPaHub {
        +selectChannel(uint8_t ch)
    }
    
    class PeriodicMeasurementAdapter~T~ {
        <<CRTP interface>>
        +bool startPeriodicMeasurement()
        +bool stopPeriodicMeasurement()
        +size_t available()
        +T oldest()
        +T latest()
    }
    
    Component <|-- UnitCO2
    Component <|-- UnitPaHub
    Component <|-- PeriodicMeasurementAdapter
    UnitUnified --> Component : manages
    Component --> Component : parent-child
```

**Diagram: Component Class Hierarchy**

Key members:
- `_adapter`: `std::shared_ptr<Adapter>` enabling adapter sharing in hub scenarios
- `_manager`: Pointer to `UnitUnified` manager if registered
- `_parent`, `_child`, `_next`, `_prev`: Linked list for parent-child topology
- `_updated`: Boolean flag indicating new measurement data availability
- `_periodic`: Boolean indicating periodic measurement mode

**Sources**: [src/M5UnitComponent.hpp:36-589](), [src/M5UnitUnified.hpp:44-130]()

### Adapter Pattern

The adapter pattern decouples components from hardware communication details through the `m5::unit::Adapter` base class and protocol-specific implementations.

```mermaid
graph LR
    subgraph "Adapter Abstraction"
        ADAPTER["Adapter<br/>Type enum<br/>Impl* _impl (Pimpl)"]
    end
    
    subgraph "I2C Implementations"
        I2C_ADAPTER["AdapterI2C"]
        WIRE["WireImpl<br/>TwoWire*<br/>address, clock"]
        BUS["BusImpl<br/>m5::hal::bus::Bus*<br/>I2CMasterAccessConfig"]
    end
    
    subgraph "Other Protocol Implementations"
        GPIO_ADAPTER["AdapterGPIO<br/>GPIOImpl<br/>RMT v1 or v2<br/>rx_pin, tx_pin"]
        UART_ADAPTER["AdapterUART<br/>UARTImpl<br/>HardwareSerial*"]
        SPI_ADAPTER["AdapterSPI<br/>SPIClassImpl<br/>SPIClass*, SPISettings<br/>cs_pin"]
    end
    
    ADAPTER --> I2C_ADAPTER
    ADAPTER --> GPIO_ADAPTER
    ADAPTER --> UART_ADAPTER
    ADAPTER --> SPI_ADAPTER
    
    I2C_ADAPTER --> WIRE
    I2C_ADAPTER --> BUS
```

**Diagram: Adapter Pattern Implementation**

The Pimpl (Pointer to Implementation) idiom is used via `std::unique_ptr<Impl> _impl` to separate interface from implementation. Each adapter type provides:

- **AdapterI2C**: Dual backend support for `TwoWire` (Arduino) via `WireImpl` and `m5::hal::bus::Bus` (M5HAL) via `BusImpl`
- **AdapterGPIO**: ESP-IDF RMT driver support with conditional compilation for RMT v1 and v2 APIs
- **AdapterUART**: `HardwareSerial` wrapper
- **AdapterSPI**: `SPIClass` wrapper with transaction management

**Sources**: [src/m5_unit_component/adapter_base.hpp:24-253](), [src/m5_unit_component/adapter_i2c.hpp:25-247](), [src/m5_unit_component/adapter.hpp:1-26]()

## Integration Patterns

M5UnitUnified supports three distinct integration patterns:

| Pattern | Manager | Update Mode | Use Case |
|---------|---------|-------------|----------|
| Simple | `UnitUnified` | Centralized `Units.update()` | Standard applications with multiple units |
| Component-Only | None | Manual `unit.update()` | Single unit, direct control |
| Self-Update | `UnitUnified` | Async via `component_config.self_update` | Real-time applications requiring non-blocking updates |

**Sources**: [README.md:46-214](), [src/M5UnitComponent.hpp:43-52]()

## Parent-Child Hierarchies

Components support daisy-chaining through parent-child relationships, enabling hub units like `UnitPaHub` to multiplex multiple child units. Children share their parent's adapter via `std::shared_ptr`, and channel selection propagates up the parent chain before I2C transactions.

```mermaid
graph TD
    HUB["UnitPaHub<br/>_adapter: shared_ptr&lt;AdapterI2C&gt;<br/>max_children: 8"]
    
    CHILD1["UnitVmeter<br/>_channel: 0<br/>_parent: &UnitPaHub<br/>_adapter: shared from parent"]
    
    CHILD2["UnitENV3<br/>_channel: 2<br/>_parent: &UnitPaHub<br/>_adapter: shared from parent"]
    
    HUB --> CHILD1
    HUB --> CHILD2
    
    CHILD1 -.shares.-> HUB
    CHILD2 -.shares.-> HUB
```

**Diagram: Parent-Child Adapter Sharing**

**Sources**: [src/M5UnitComponent.hpp:238-270](), [src/M5UnitComponent.cpp:67-134]()

## Platform Support

**Framework**: Arduino (ESP-IDF support planned via M5HAL)

**Platform**: ESP32 (espressif32 @ 6.8.1)

**Supported Boards** (14 total):
- Core series: M5Stack Grey, Core2, CoreS3
- Compact: Fire, StampS3, Dial
- Atom series: AtomMatrix, AtomS3, AtomS3R
- IoT/Wearable: NanoC6 (ESP32-C6), StickCPlus, StickCPlus2
- E-Paper: Paper, CoreInk

**Dependencies**:
- `M5Utility` (>= 0.0.9): Common utilities
- `M5HAL`: Hardware abstraction layer
- `M5Unified`: Device initialization and pin mapping

**Sources**: [platformio.ini:1-353](), [library.json:13-23]()

## Key Classes and Namespaces

All library components reside within the `m5::unit` namespace:

| Class | File | Purpose |
|-------|------|---------|
| `m5::unit::Component` | [src/M5UnitComponent.hpp:36-589]() | Base class for all units |
| `m5::unit::UnitUnified` | [src/M5UnitUnified.hpp:48-130]() | Manager for component registration and lifecycle |
| `m5::unit::Adapter` | [src/m5_unit_component/adapter_base.hpp:25-237]() | Abstract adapter interface |
| `m5::unit::AdapterI2C` | [src/m5_unit_component/adapter_i2c.hpp:25-247]() | I2C communication adapter |
| `m5::unit::AdapterGPIO` | [src/m5_unit_component/adapter_gpio_v1.hpp:28-31]() | GPIO/RMT communication adapter |
| `m5::unit::AdapterUART` | [src/m5_unit_component/adapter_uart.hpp]() | UART communication adapter |
| `m5::unit::AdapterSPI` | [src/m5_unit_component/adapter_spi.hpp:26-115]() | SPI communication adapter |
| `m5::unit::PeriodicMeasurementAdapter` | [src/M5UnitComponent.hpp:607-687]() | CRTP interface for periodic measurements |

**Sources**: [src/M5UnitComponent.hpp:27-28](), [src/M5UnitUnified.hpp:37-42]()

## Type Definitions

Core types are defined in `m5::unit::types`:

- `types::uid_t` (uint32_t): Component unique identifier
- `types::attr_t` (uint32_t): Component attribute bits (AccessI2C, AccessGPIO, AccessUART, AccessSPI)
- `types::elapsed_time_t` (unsigned long): Elapsed time in milliseconds
- `types::category_t` (enum): Component category for static dispatch

**Sources**: [src/m5_unit_component/types.hpp:29-54]()

## Library Version and Status

**Current Version**: 0.3.0 (Alpha)

The library is actively developed and considered alpha quality. The API may change in future releases. Production use should account for potential breaking changes.

**Sources**: [library.json:17](), [library.properties:2]()
