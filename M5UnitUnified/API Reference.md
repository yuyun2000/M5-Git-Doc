M5UnitUnified API Reference

# API Reference

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [library.json](library.json)
- [library.properties](library.properties)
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



This document provides a comprehensive reference for all public classes, methods, and types in the M5UnitUnified library. The API is organized into three primary layers: the Component system for individual units, the UnitUnified manager for centralized control, and the Adapter abstractions for hardware communication.

For usage patterns and integration examples, see [Usage Patterns](#5). For detailed implementation of communication protocols, see [Communication Protocols](#4). For the underlying architecture, see [Core Architecture](#3).

## API Organization

The M5UnitUnified API is structured into three subsystems, each documented in dedicated subsections:

- **[Component API](#9.1)**: Base class methods for individual unit lifecycle, properties, I/O operations, and parent-child relationships
- **[UnitUnified API](#9.2)**: Manager class methods for registration, initialization, and batch updates
- **[Adapter APIs](#9.3)**: Hardware abstraction interfaces for I2C, GPIO, UART, and SPI communication

## Class Hierarchy Overview

```mermaid
classDiagram
    class Component {
        +begin() bool
        +update(force) void
        +assign(...) bool
        +add(child, channel) bool
        +deviceName() const char*
        +identifier() uid_t
        +attribute() attr_t
        +address() uint8_t
        +adapter() Adapter*
        +order() uint32_t
        +channel() int16_t
        +updated() bool
        +inPeriodic() bool
    }
    
    class UnitUnified {
        +add(Component, TwoWire) bool
        +add(Component, rx_pin, tx_pin) bool
        +add(Component, HardwareSerial) bool
        +add(Component, SPIClass, SPISettings) bool
        +add(Component, Bus*) bool
        +begin() bool
        +update(force) void
        +debugInfo() string
    }
    
    class Adapter {
        +type() Type
        +readWithTransaction(data, len) error_t
        +writeWithTransaction(data, len, exparam) error_t
        +generalCall(data, len) error_t
        +pinModeRX(mode) error_t
        +pinModeTX(mode) error_t
        +duplicate(addr) Adapter*
    }
    
    class AdapterI2C {
        +address() uint8_t
        +setAddress(addr) void
        +clock() uint32_t
        +setClock(clock) void
        +scl() int16_t
        +sda() int16_t
        +begin() bool
        +end() bool
    }
    
    class AdapterGPIO {
        +rx_pin() int8_t
        +tx_pin() int8_t
        +writeDigitalRX(high) error_t
        +readDigitalRX(high) error_t
        +writeAnalogRX(v) error_t
        +readAnalogRX(v) error_t
        +pulseInRX(duration, state, timeout) error_t
    }
    
    class AdapterUART {
        +getSerial() HardwareSerial*
    }
    
    class AdapterSPI {
        +cs_pin() uint8_t
        +beginTransaction() void
        +endTransaction() void
    }
    
    class PeriodicMeasurementAdapter~Derived, MD~ {
        +startPeriodicMeasurement(...) bool
        +stopPeriodicMeasurement(...) bool
        +available() size_t
        +empty() bool
        +full() bool
        +oldest() MD
        +latest() MD
        +discard() void
        +flush() void
    }
    
    UnitUnified "1" --> "*" Component : manages
    Component "1" --> "1" Adapter : owns via shared_ptr
    Adapter <|-- AdapterI2C
    Adapter <|-- AdapterGPIO
    Adapter <|-- AdapterUART
    Adapter <|-- AdapterSPI
    Component <|.. PeriodicMeasurementAdapter : CRTP
```

**Sources:** [src/M5UnitComponent.hpp:37-588](), [src/M5UnitUnified.hpp:49-126](), [src/m5_unit_component/adapter_base.hpp:25-237]()

## Core Type Definitions

The library uses specific type aliases and enumerations for consistent type safety across all APIs.

### Type Aliases

| Type | Definition | Purpose |
|------|------------|---------|
| `types::uid_t` | `uint32_t` | Component unique identifier |
| `types::attr_t` | `uint32_t` | Component attribute bits |
| `types::elapsed_time_t` | `unsigned long` | Elapsed time in milliseconds |

### Attribute Constants

Attribute bits are used to indicate which communication protocols a component supports:

| Constant | Value | Description |
|----------|-------|-------------|
| `types::attribute::AccessI2C` | `0x00000001` | I2C communication support |
| `types::attribute::AccessGPIO` | `0x00000002` | GPIO communication support |
| `types::attribute::AccessUART` | `0x00000004` | UART communication support |
| `types::attribute::AccessSPI` | `0x00000008` | SPI communication support |

**Sources:** [src/m5_unit_component/types.hpp:40-52]()

### Adapter Type Enumeration

The `Adapter::Type` enumeration identifies the communication protocol implemented by an adapter:

```cpp
enum class Adapter::Type : uint8_t {
    Unknown,
    I2C,
    GPIO,
    UART,
    SPI,
};
```

**Sources:** [src/m5_unit_component/adapter_base.hpp:27-33]()

### GPIO Mode Enumeration

The `gpio::Mode` enumeration specifies pin configuration modes:

```cpp
enum class gpio::Mode : uint8_t {
    Input,
    Output,
    Pullup,
    InputPullup,
    Pulldown,
    InputPulldown,
    OpenDrain,
    OutputOpenDrain,
    Analog,
    RmtRX = 0x80,  // RMT receiver mode
    RmtTX,         // RMT transmitter mode
    RmtRXTX,       // RMT transceiver mode
};
```

**Sources:** [src/m5_unit_component/types.hpp:61-75]()

## Component Configuration Structure

Components are configured via the `component_config_t` structure passed to or retrieved from component instances:

```mermaid
classDiagram
    class component_config_t {
        +uint32_t clock
        +uint32_t stored_size
        +bool self_update
        +uint8_t max_children
    }
    
    class Component {
        -component_config_t _component_cfg
    }
    
    Component --> component_config_t : configures via
    
    note for component_config_t "clock: Communication frequency (default 100kHz)\nstored_size: Max periodic data to store (default 1)\nself_update: User manages update() calls (default false)\nmax_children: Max child units (default 0)"
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `clock` | `uint32_t` | `100000` | Communication clock frequency in Hz |
| `stored_size` | `uint32_t` | `1` | Maximum number of periodic measurement data samples to store |
| `self_update` | `bool` | `false` | If true, user calls `update()` manually; if false, `UnitUnified` manages updates |
| `max_children` | `uint8_t` | `0` | Maximum number of child units that can be connected (for hub units) |

**Sources:** [src/M5UnitComponent.hpp:43-52]()

## Return Value Conventions

### Error Handling

All adapter I/O operations return `m5::hal::error::error_t` enumeration values:

| Value | Meaning |
|-------|---------|
| `m5::hal::error::error_t::OK` | Operation succeeded |
| `m5::hal::error::error_t::I2C_BUS_ERROR` | I2C communication failure |
| `m5::hal::error::error_t::UNKNOWN_ERROR` | Unspecified error |
| `m5::hal::error::error_t::INVALID_ARGUMENT` | Invalid parameter provided |

### Boolean Returns

Component lifecycle and configuration methods return `bool`:
- `true`: Operation succeeded
- `false`: Operation failed

**Sources:** [src/m5_unit_component/adapter_base.hpp:44-115]()

## Component Static Properties

Every derived component class must define three static properties that uniquely identify the unit type:

```cpp
class UnitCO2 : public Component {
public:
    static const types::uid_t uid;      // Unique 32-bit identifier
    static const types::attr_t attr;    // Attribute bitmask
    static const char name[];           // Human-readable name string
};
```

These properties are accessed via virtual methods:
- `deviceName()` returns the name string
- `identifier()` returns the unique ID
- `attribute()` returns the attribute bitmask
- `category()` returns the unit category enum

**Sources:** [src/M5UnitComponent.hpp:57-59](), [src/M5UnitComponent.hpp:118-137]()

## Relationship Between API Layers

```mermaid
graph TB
    subgraph "Application Layer"
        USER["User Code<br/>setup() / loop()"]
    end
    
    subgraph "Manager Layer - UnitUnified"
        ADD["add(component, wire/gpio/uart/spi)"]
        BEGIN["begin()"]
        UPDATE["update()"]
        DEBUG["debugInfo()"]
    end
    
    subgraph "Component Layer"
        COMP_BEGIN["Component::begin()"]
        COMP_UPDATE["Component::update()"]
        COMP_ASSIGN["Component::assign()"]
        COMP_ADD["Component::add(child, ch)"]
        COMP_PROPS["Component::deviceName()<br/>identifier()<br/>address()<br/>order()<br/>channel()<br/>updated()"]
    end
    
    subgraph "I/O Layer - Component Methods"
        READ["readRegister*()<br/>readWithTransaction()"]
        WRITE["writeRegister*()<br/>writeWithTransaction()"]
        GPIO_OPS["pinModeRX/TX()<br/>writeDigitalRX/TX()<br/>readAnalogRX/TX()<br/>pulseInRX/TX()"]
    end
    
    subgraph "Adapter Layer"
        ADAPTER["Adapter::readWithTransaction()<br/>Adapter::writeWithTransaction()<br/>Adapter::pinModeRX/TX()"]
    end
    
    subgraph "Hardware Layer"
        WIRE["TwoWire"]
        SERIAL["HardwareSerial"]
        SPI_HW["SPIClass"]
        GPIO_HW["ESP-IDF GPIO/RMT"]
        HAL["m5::hal::bus::Bus"]
    end
    
    USER --> ADD
    USER --> BEGIN
    USER --> UPDATE
    USER --> DEBUG
    
    ADD --> COMP_ASSIGN
    BEGIN --> COMP_BEGIN
    UPDATE --> COMP_UPDATE
    
    COMP_ADD --> COMP_ASSIGN
    
    READ --> ADAPTER
    WRITE --> ADAPTER
    GPIO_OPS --> ADAPTER
    
    ADAPTER --> WIRE
    ADAPTER --> SERIAL
    ADAPTER --> SPI_HW
    ADAPTER --> GPIO_HW
    ADAPTER --> HAL
    
    style USER fill:#f9f9f9
    style ADD fill:#e1f5ff
    style BEGIN fill:#e1f5ff
    style UPDATE fill:#e1f5ff
    style COMP_BEGIN fill:#fff5e1
    style COMP_UPDATE fill:#fff5e1
    style ADAPTER fill:#ffe1e1
```

**Sources:** [src/M5UnitUnified.hpp:49-126](), [src/M5UnitComponent.hpp:37-588](), [src/m5_unit_component/adapter_base.hpp:25-237]()

## Pimpl Pattern in Adapters

All adapter classes use the Pimpl (Pointer to Implementation) idiom to hide platform-specific details. The public `Adapter` interface delegates to a private `Adapter::Impl` subclass:

```mermaid
graph LR
    subgraph "Public Interface"
        ADAPTER["Adapter"]
    end
    
    subgraph "Private Implementation"
        IMPL["Adapter::Impl"]
        WIRE_IMPL["AdapterI2C::WireImpl"]
        BUS_IMPL["AdapterI2C::BusImpl"]
        GPIO_IMPL_V1["AdapterGPIO::GPIOImplV1"]
        GPIO_IMPL_V2["AdapterGPIO::GPIOImplV2"]
        UART_IMPL["AdapterUART::UARTImpl"]
        SPI_IMPL["AdapterSPI::SPIClassImpl"]
    end
    
    ADAPTER --> IMPL
    IMPL <|-- WIRE_IMPL
    IMPL <|-- BUS_IMPL
    IMPL <|-- GPIO_IMPL_V1
    IMPL <|-- GPIO_IMPL_V2
    IMPL <|-- UART_IMPL
    IMPL <|-- SPI_IMPL
    
    WIRE_IMPL --> WIRE["TwoWire*"]
    BUS_IMPL --> BUS["m5::hal::bus::Bus*"]
    GPIO_IMPL_V1 --> RMT_V1["ESP-IDF RMT v1"]
    GPIO_IMPL_V2 --> RMT_V2["ESP-IDF RMT v2"]
    UART_IMPL --> SERIAL["HardwareSerial*"]
    SPI_IMPL --> SPI_CLASS["SPIClass*"]
```

The `Adapter` class stores a `std::unique_ptr<Impl>` and forwards all method calls to the implementation. This allows:
1. Different hardware backends (Arduino vs M5HAL)
2. Platform-specific optimizations
3. Conditional compilation without exposing details

**Sources:** [src/m5_unit_component/adapter_base.hpp:35-116](), [src/m5_unit_component/adapter_base.hpp:232-237]()

## CRTP-Based Periodic Measurement Interface

Units that perform periodic measurements can inherit from `PeriodicMeasurementAdapter<Derived, MD>`, a CRTP (Curiously Recurring Template Pattern) interface class:

```mermaid
classDiagram
    class PeriodicMeasurementAdapter~Derived, MD~ {
        <<interface>>
        +startPeriodicMeasurement(...) bool
        +stopPeriodicMeasurement(...) bool
        +available() size_t
        +empty() bool
        +full() bool
        +oldest() MD
        +latest() MD
        +discard() void
        +flush() void
    }
    
    class UnitSCD40 {
        -CircularBuffer~Data~ _data
        +start_periodic_measurement() bool
        +stop_periodic_measurement() bool
        +oldest_periodic_data() Data
        +latest_periodic_data() Data
    }
    
    PeriodicMeasurementAdapter <|.. UnitSCD40 : CRTP inheritance
    
    note for UnitSCD40 "Derived class must implement:\n- start_periodic_measurement()\n- stop_periodic_measurement()\n- oldest_periodic_data()\n- latest_periodic_data()\n- std::unique_ptr<CircularBuffer<MD>> _data"
```

The derived class must provide:
1. `_data` member: `std::unique_ptr<m5::container::CircularBuffer<MD>>`
2. `start_periodic_measurement(...)` method
3. `stop_periodic_measurement(...)` method
4. `oldest_periodic_data()` method
5. `latest_periodic_data()` method
6. Five virtual methods from the interface (implemented via macro)

The `M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER` macro generates the required virtual method implementations automatically.

**Sources:** [src/M5UnitComponent.hpp:607-687](), [src/M5UnitComponent.hpp:724-755]()

## Helper Macros for Derived Classes

Two builder macros simplify the creation of derived component classes:

### M5_UNIT_COMPONENT_HPP_BUILDER

Generates boilerplate for component-specific static properties and virtual method overrides:

```cpp
class UnitCO2 : public Component {
    M5_UNIT_COMPONENT_HPP_BUILDER(UnitCO2, 0x62);
    // Expands to:
    // - DEFAULT_ADDRESS constant
    // - Static uid, attr, name declarations
    // - Copy/move constructor/assignment declarations
    // - Virtual method overrides for unit_device_name(), unit_identifier(), unit_attribute()
};
```

### M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER

Generates boilerplate for periodic measurement interface:

```cpp
class UnitSCD40 : public Component, 
                  public PeriodicMeasurementAdapter<UnitSCD40, UnitSCD40::Data> {
    M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER(UnitSCD40, UnitSCD40::Data);
    // Expands to:
    // - Friend declaration for PeriodicMeasurementAdapter
    // - oldest_periodic_data() implementation
    // - latest_periodic_data() implementation
    // - Five virtual method overrides for data management
};
```

**Sources:** [src/M5UnitComponent.hpp:694-721](), [src/M5UnitComponent.hpp:724-755]()

## Iterator Interface for Child Components

Components that act as hubs (e.g., `UnitPaHub`) can iterate over their children using standard C++ iterator patterns:

```cpp
// Example: Iterate over all children of a hub component
for (auto it = hub.childBegin(); it != hub.childEnd(); ++it) {
    M5_LIB_LOGI("Child: %s on channel %d", it->deviceName(), it->channel());
}
```

The iterator implementation is a forward iterator that traverses the linked list of sibling components:

| Type | Description |
|------|-------------|
| `Component::child_iterator` | Non-const iterator type |
| `Component::const_child_iterator` | Const iterator type |

| Method | Return Type | Description |
|--------|-------------|-------------|
| `childBegin()` | `child_iterator` | Iterator to first child |
| `childEnd()` | `child_iterator` | Iterator past last child |

**Sources:** [src/M5UnitComponent.hpp:273-336]()

## Transaction Guard Pattern

For adapters that require explicit transaction boundaries (e.g., SPI), use the `transaction_guard` RAII helper:

```cpp
{
    transaction_guard guard(adapter);
    // adapter->beginTransaction() called automatically
    
    adapter->writeWithTransaction(data, len);
    adapter->readWithTransaction(buffer, size);
    
    // adapter->endTransaction() called automatically on scope exit
}
```

The guard ensures `endTransaction()` is called even if an exception occurs, preventing deadlocks or bus hangs.

**Sources:** [src/m5_unit_component/adapter_base.hpp:239-249]()
