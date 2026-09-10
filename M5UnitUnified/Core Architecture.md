M5UnitUnified Core Architecture

# Core Architecture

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



## Overview

The M5UnitUnified library is built on four fundamental design patterns that enable unified handling of 40+ diverse M5Stack sensor units:

1. **Component System** - The `m5::unit::Component` base class provides lifecycle management and communication methods
2. **UnitUnified Manager** - The `m5::unit::UnitUnified` class orchestrates registration, initialization, and updates
3. **Adapter Pattern** - The `m5::unit::Adapter` hierarchy abstracts I2C, GPIO, UART, and SPI protocols
4. **Parent-Child Hierarchies** - Linked-list topology enables hub units to multiplex child components

This page provides an architectural overview of these core abstractions. Detailed information about each subsystem is covered in the following subsections.

---

## Architectural Overview

The M5UnitUnified architecture separates concerns into three layers:

**Application Layer**: User code instantiates unit components and registers them with the `UnitUnified` manager.

**Component Layer**: The `Component` base class ([src/M5UnitComponent.hpp:35-588]()) provides a unified interface that all M5Stack units inherit. Each component owns a `std::shared_ptr<Adapter>` for communication.

**Adapter Layer**: The `Adapter` hierarchy ([src/m5_unit_component/adapter_base.hpp:25-229]()) abstracts hardware communication through runtime polymorphism, supporting multiple implementations per protocol (e.g., Arduino `TwoWire` vs M5HAL `Bus` for I2C).

### Core Class Relationships

```mermaid
graph TB
    subgraph AppLayer["Application Code"]
        APP["User Application"]
    end
    
    subgraph CompLayer["Component Layer"]
        COMP["m5::unit::Component"]
        UNIT_ENV["UnitSCD40"]
        UNIT_HUB["UnitPaHub2"]
        UNIT_METER["UnitVmeter"]
        
        UNIT_ENV -->|inherits| COMP
        UNIT_HUB -->|inherits| COMP
        UNIT_METER -->|inherits| COMP
    end
    
    subgraph MgrLayer["Manager Layer"]
        UNIFIED["m5::unit::UnitUnified<br/>_units: std::vector&lt;Component*&gt;"]
    end
    
    subgraph AdapterLayer["Adapter Layer"]
        ADAPTER_BASE["m5::unit::Adapter<br/>_type: Type<br/>_impl: std::unique_ptr&lt;Impl&gt;"]
        ADAPTER_I2C["m5::unit::AdapterI2C"]
        ADAPTER_GPIO["m5::unit::AdapterGPIO"]
        ADAPTER_UART["m5::unit::AdapterUART"]
        ADAPTER_SPI["m5::unit::AdapterSPI"]
        
        ADAPTER_I2C -->|inherits| ADAPTER_BASE
        ADAPTER_GPIO -->|inherits| ADAPTER_BASE
        ADAPTER_UART -->|inherits| ADAPTER_BASE
        ADAPTER_SPI -->|inherits| ADAPTER_BASE
    end
    
    subgraph ImplLayer["Implementation Layer"]
        WIRE_IMPL["AdapterI2C::WireImpl<br/>_wire: TwoWire*"]
        BUS_IMPL["AdapterI2C::BusImpl<br/>_bus: m5::hal::bus::Bus*"]
        GPIO_IMPL["AdapterGPIO::GPIOImpl<br/>_rx_pin, _tx_pin"]
        SERIAL_IMPL["AdapterUART::SerialImpl<br/>_serial: HardwareSerial*"]
        SPI_IMPL["AdapterSPI::SPIClassImpl<br/>_spi: SPIClass*"]
        
        ADAPTER_I2C -->|"_impl"| WIRE_IMPL
        ADAPTER_I2C -->|"_impl"| BUS_IMPL
        ADAPTER_GPIO -->|"_impl"| GPIO_IMPL
        ADAPTER_UART -->|"_impl"| SERIAL_IMPL
        ADAPTER_SPI -->|"_impl"| SPI_IMPL
    end
    
    APP -->|"Units.add(unit, Wire)"| UNIFIED
    UNIFIED -->|"_units vector"| COMP
    COMP -->|"_adapter: std::shared_ptr"| ADAPTER_BASE
```

**Sources**: [src/M5UnitComponent.hpp:35-588](), [src/M5UnitUnified.hpp:47-117](), [src/m5_unit_component/adapter_base.hpp:25-229]()

---

## Component Base Class

The `Component` class ([src/M5UnitComponent.hpp:35-588]()) is the foundation of the architecture. All M5Stack units derive from this class and implement three critical methods:

| Method | Purpose | Default Implementation |
|--------|---------|----------------------|
| `begin()` | Initialize hardware | Returns `true` |
| `update(bool force)` | Read sensor data | Empty (no-op) |
| `unit_device_name()` | Return device name | Pure virtual |

### Component Member Variables

```mermaid
graph LR
    COMPONENT["Component instance"]
    
    COMPONENT -->|"_adapter<br/>std::shared_ptr&lt;Adapter&gt;"| ADAPTER["Adapter<br/>Protocol abstraction"]
    COMPONENT -->|"_manager<br/>UnitUnified*"| MANAGER["UnitUnified<br/>Lifecycle manager"]
    COMPONENT -->|"_parent<br/>Component*"| PARENT["Parent Component"]
    COMPONENT -->|"_next, _prev<br/>Component*"| SIBLINGS["Sibling list"]
    COMPONENT -->|"_child<br/>Component*"| CHILDREN["First child"]
    
    COMPONENT -->|"_addr: uint8_t<br/>_channel: int16_t<br/>_order: uint32_t<br/>_begun: bool"| STATE["State fields"]
```

**Sources**: [src/M5UnitComponent.hpp:571-586](), [src/M5UnitComponent.cpp:24-26]()

The `_adapter` uses `std::shared_ptr` to enable efficient sharing between parent and child components in hub topologies (see [Parent-Child Hierarchies](#3.4)).

### Static Member Pattern

Each derived component must define three static members using the `M5_UNIT_COMPONENT_HPP_BUILDER` macro ([src/M5UnitComponent.hpp:694-721]()):

```cpp
static const types::uid_t uid;        // Unique 32-bit identifier
static const types::attr_t attr;      // Capability bitmask
static const char name[];             // Human-readable name
constexpr static uint8_t DEFAULT_ADDRESS;  // I2C address
```

These enable runtime type identification and configuration validation without RTTI.

**Sources**: [src/M5UnitComponent.hpp:52-58](), [src/M5UnitComponent.hpp:694-721]()

---

## UnitUnified Manager

The `UnitUnified` class ([src/M5UnitUnified.hpp:47-117]()) orchestrates the lifecycle of multiple components through a `std::vector<Component*>` container ([src/M5UnitUnified.hpp:113]()).

### Manager Registration and Update Flow

```mermaid
sequenceDiagram
    participant App as "Application"
    participant Manager as "UnitUnified"
    participant Comp as "Component"
    participant Adapter as "Adapter"
    
    Note over App,Adapter: Registration Phase
    App->>Manager: Units.add(component, Wire)
    Manager->>Comp: component.assign(Wire)
    Comp->>Adapter: new AdapterI2C(Wire, addr, clock)
    Comp->>Comp: _adapter = std::shared_ptr
    Manager->>Comp: _manager = this
    Manager->>Comp: _order = ++_registerCount
    Manager->>Manager: _units.push_back(&component)
    
    alt Component has children
        Manager->>Manager: add_children(component)
        Note over Manager: Recursively register children
    end
    
    Note over App,Adapter: Initialization Phase
    App->>Manager: Units.begin()
    loop For each component in _units
        Manager->>Comp: component->begin()
        Comp->>Adapter: Initialize hardware
        Comp->>Comp: _begun = true
        Comp-->>Manager: bool success
    end
    Manager-->>App: bool all_succeeded
    
    Note over App,Adapter: Update Phase
    loop Main loop
        App->>Manager: Units.update()
        loop For each component
            alt self_update == false
                Manager->>Comp: component->update(force)
                Comp->>Adapter: Read sensor data
                Comp->>Comp: _updated = true
            end
        end
    end
```

**Sources**: [src/M5UnitUnified.cpp:18-96](), [src/M5UnitUnified.cpp:124-134](), [src/M5UnitUnified.cpp:136-144]()

### Registration Order Tracking

The manager assigns each component a unique `_order` value using a static counter ([src/M5UnitUnified.cpp:16]()):

```cpp
static uint32_t _registerCount{0};  // Global registration counter
```

This enables deterministic update ordering and debugging. The order is assigned during `add()` ([src/M5UnitUnified.cpp:33](), [src/M5UnitUnified.cpp:52]()).

**Sources**: [src/M5UnitUnified.hpp:116](), [src/M5UnitUnified.cpp:16](), [src/M5UnitUnified.cpp:33]()

---

## Adapter Pattern Implementation

The adapter pattern uses **runtime polymorphism** with a two-level hierarchy:

1. **Adapter subclasses** (`AdapterI2C`, `AdapterGPIO`, `AdapterUART`) define protocol-specific interfaces
2. **Impl subclasses** (`WireImpl`, `BusImpl`, `GPIOImpl`, `SerialImpl`) implement hardware-specific logic

### Adapter Hierarchy and Implementation Selection

```mermaid
graph TB
    subgraph Level1["Level 1: Protocol Abstraction"]
        ADAPTER["m5::unit::Adapter<br/>_type: Type<br/>_impl: std::unique_ptr&lt;Impl&gt;"]
        
        ADAPTER_I2C["m5::unit::AdapterI2C<br/>duplicate(addr)<br/>setAddress(addr)<br/>sda() scl()"]
        ADAPTER_GPIO["m5::unit::AdapterGPIO<br/>rx_pin() tx_pin()<br/>pushPin() popPin()"]
        ADAPTER_UART["m5::unit::AdapterUART<br/>flush() setTimeout()"]
        ADAPTER_SPI["m5::unit::AdapterSPI<br/>cs_pin()<br/>beginTransaction()"]
        
        ADAPTER -->|"Type::I2C"| ADAPTER_I2C
        ADAPTER -->|"Type::GPIO"| ADAPTER_GPIO
        ADAPTER -->|"Type::UART"| ADAPTER_UART
        ADAPTER -->|"Type::SPI"| ADAPTER_SPI
    end
    
    subgraph Level2["Level 2: Implementation Selection"]
        IMPL_BASE["Adapter::Impl<br/>virtual base class"]
        
        subgraph I2CImpl["I2C Implementations"]
            WIRE["AdapterI2C::WireImpl<br/>TwoWire*"]
            BUS["AdapterI2C::BusImpl<br/>m5::hal::bus::Bus*"]
        end
        
        subgraph GPIOImpl["GPIO Implementations"]
            GPIO_V1["AdapterGPIO::GPIOImplV1<br/>RMT v1 API"]
            GPIO_V2["AdapterGPIO::GPIOImplV2<br/>RMT v2 API"]
        end
        
        subgraph UARTImpl["UART Implementation"]
            SERIAL["AdapterUART::SerialImpl<br/>HardwareSerial*"]
        end
        
        subgraph SPIImpl["SPI Implementation"]
            SPI_CLASS["AdapterSPI::SPIClassImpl<br/>SPIClass*"]
        end
        
        IMPL_BASE -.-> WIRE
        IMPL_BASE -.-> BUS
        IMPL_BASE -.-> GPIO_V1
        IMPL_BASE -.-> GPIO_V2
        IMPL_BASE -.-> SERIAL
        IMPL_BASE -.-> SPI_CLASS
        
        ADAPTER_I2C -->|"_impl"| WIRE
        ADAPTER_I2C -->|"_impl"| BUS
        ADAPTER_GPIO -->|"_impl"| GPIO_V1
        ADAPTER_GPIO -->|"_impl"| GPIO_V2
        ADAPTER_UART -->|"_impl"| SERIAL
        ADAPTER_SPI -->|"_impl"| SPI_CLASS
    end
```

**Sources**: [src/m5_unit_component/adapter_base.hpp:25-229](), [src/m5_unit_component/adapter_i2c.hpp](), [src/m5_unit_component/adapter_gpio_v1.hpp](), [src/m5_unit_component/adapter_uart.hpp]()

### Implementation Selection

The correct implementation is selected at compile-time or runtime:

| Adapter | Selection Mechanism | Source Files |
|---------|-------------------|--------------|
| **I2C** | Constructor argument (TwoWire vs Bus) | [adapter_i2c.cpp:323-345]() |
| **GPIO** | Preprocessor macro `M5_UNIT_UNIFIED_USING_RMT_V2` | [adapter.hpp:17-21]() |
| **UART** | Constructor argument (HardwareSerial) | [adapter_uart.cpp:58-61]() |

The `Adapter::Type` enum ([src/m5_unit_component/adapter_base.hpp:27-33]()) enables runtime type checking via `Component::asAdapter<T>()` ([src/M5UnitComponent.hpp:165-180]()).

**Sources**: [src/m5_unit_component/adapter.hpp:17-21](), [src/m5_unit_component/adapter_base.hpp:27-33](), [src/m5_unit_component/adapter_i2c.cpp:323-345]()

---

## Shared Ownership Model

Components in parent-child relationships share a single `Adapter` instance through `std::shared_ptr` to avoid duplicate I2C transactions and bus contention.

### Adapter Sharing Through std::shared_ptr

```mermaid
graph TB
    subgraph AppLayer["Application Layer"]
        APP["Application<br/>Units.add(hub, Wire)"]
    end
    
    subgraph HubLayer["Hub Component Parent"]
        HUB["UnitPaHub2<br/>_addr = 0x70"]
        HUB_ADAPTER["_adapter<br/>std::shared_ptr"]
        HUB -->|owns| HUB_ADAPTER
    end
    
    subgraph ChildLayer["Child Components"]
        CHILD1["UnitCO2<br/>_channel = 0"]
        CHILD2["UnitVmeter<br/>_channel = 1"]
        CHILD3["UnitHEART<br/>_channel = 2"]
        
        CHILD1_ADAPTER["_adapter<br/>std::shared_ptr"]
        CHILD2_ADAPTER["_adapter<br/>std::shared_ptr"]
        CHILD3_ADAPTER["_adapter<br/>std::shared_ptr"]
        
        CHILD1 -->|owns| CHILD1_ADAPTER
        CHILD2 -->|owns| CHILD2_ADAPTER
        CHILD3 -->|owns| CHILD3_ADAPTER
    end
    
    subgraph SharedInst["Shared Adapter Instance"]
        ADAPTER["AdapterI2C<br/>use_count() = 4<br/>_addr = 0x70"]
    end
    
    HUB_ADAPTER -.->|points to| ADAPTER
    CHILD1_ADAPTER -.->|points to| ADAPTER
    CHILD2_ADAPTER -.->|points to| ADAPTER
    CHILD3_ADAPTER -.->|points to| ADAPTER
    
    APP -->|"1. component.assign(Wire)"| HUB
    HUB -->|"2. _adapter = std::make_shared"| HUB_ADAPTER
    HUB -->|"3. ensure_adapter(ch)"| CHILD1
    HUB -->|"3. ensure_adapter(ch)"| CHILD2
    HUB -->|"3. ensure_adapter(ch)"| CHILD3
```

**Sources**: [src/M5UnitComponent.hpp:573](), [src/M5UnitUnified.cpp:99-122]()

### Shared Adapter Lifecycle

When `UnitUnified::add()` is called with a parent component:

1. Parent's `assign()` creates the `Adapter` as a `std::shared_ptr` ([src/M5UnitComponent.cpp:125-131]())
2. Manager calls `add_children()` to recursively register children ([src/M5UnitUnified.cpp:99-122]())
3. For each child, parent's `ensure_adapter(ch)` returns the same `shared_ptr` ([src/M5UnitComponent.hpp:526-529]())
4. Child's `_adapter` shares ownership of the same instance ([src/M5UnitUnified.cpp:111]())

The `use_count()` can be inspected for debugging via `Component::debugInfo()` ([src/M5UnitComponent.cpp:367-368]()).

**Sources**: [src/M5UnitComponent.cpp:125-131](), [src/M5UnitUnified.cpp:99-122](), [src/M5UnitComponent.hpp:526-529]()

---

## Communication Flow

All component communication routes through the adapter layer, enabling protocol abstraction and channel multiplexing.

### I2C Transaction Flow with Channel Selection

```mermaid
sequenceDiagram
    participant Comp as "Component<br/>UnitSCD40"
    participant Parent as "Parent<br/>UnitPaHub2"
    participant Adapter as "AdapterI2C<br/>shared"
    participant Impl as "WireImpl"
    participant HW as "TwoWire"
    
    Note over Comp,HW: Register Write Transaction
    Comp->>Comp: writeRegister8(0x21, 0xB1)
    Comp->>Comp: selectChannel(channel())
    
    alt Component has parent
        Comp->>Parent: parent->selectChannel(0)
        Parent->>Parent: select_channel(0)
        Parent->>Adapter: writeRegister8(0x70, 0x01)
        Note over Adapter,HW: Hub selects channel
    end
    
    Comp->>Adapter: writeWithTransaction(reg, data, len)
    Adapter->>Impl: _impl->writeWithTransaction(reg, data, len)
    Impl->>HW: _wire->setClock(_clock)
    Impl->>HW: _wire->beginTransmission(_addr)
    Impl->>HW: _wire->write(reg)
    Impl->>HW: _wire->write(data, len)
    Impl->>HW: _wire->endTransmission(stop)
    HW-->>Impl: uint8_t error
    Impl-->>Adapter: m5::hal::error::error_t
    Adapter-->>Comp: m5::hal::error::error_t
    
    Note over Comp,HW: Register Read Transaction
    Comp->>Comp: readRegister(0x22, buf, len, delay)
    Comp->>Comp: selectChannel(channel())
    
    alt Component has parent
        Comp->>Parent: parent->selectChannel(0)
    end
    
    Comp->>Adapter: writeWithTransaction(0x22, nullptr, 0)
    Note over Adapter,HW: Write register address
    
    Comp->>Comp: delay(delayMillis)
    
    Comp->>Adapter: readWithTransaction(buf, len)
    Adapter->>Impl: _impl->readWithTransaction(buf, len)
    Impl->>HW: _wire->requestFrom(_addr, len)
    
    loop For each byte
        HW-->>Impl: _wire->read()
    end
    
    Impl-->>Adapter: error_t::OK
    Adapter-->>Comp: error_t::OK
    Comp->>Comp: Process data
```

**Sources**: [src/M5UnitComponent.cpp:192-202](), [src/M5UnitComponent.cpp:166-171](), [src/M5UnitComponent.cpp:157-164](), [src/m5_unit_component/adapter_i2c.cpp:87-98]()

### Channel Selection Recursion

The `selectChannel()` method ([src/M5UnitComponent.cpp:157-164]()) implements recursive traversal up the parent chain. This ensures all intermediate hubs configure their multiplexers before communication:

```cpp
bool Component::selectChannel(const uint8_t ch) {
    bool ret{true};
    if (hasParent()) {
        ret = _parent->selectChannel(channel());  // Recurse up
    }
    return ret && (select_channel(ch) == m5::hal::error::error_t::OK);
}
```

For hub devices like `UnitPaHub2`, the `select_channel()` virtual method ([src/M5UnitComponent.hpp:532-535]()) writes to the hub's control register to activate the specified channel.

**Sources**: [src/M5UnitComponent.cpp:157-164](), [src/M5UnitComponent.hpp:532-535]()

---

## Configuration and Lifecycle

Component behavior is controlled through `component_config_t` ([src/M5UnitComponent.hpp:41-50]()).

### Configuration Structure

| Field | Type | Default | Purpose |
|-------|------|---------|---------|
| `clock` | `uint32_t` | 100000 | I2C clock frequency (Hz) |
| `stored_size` | `uint32_t` | 1 | Circular buffer size for periodic measurements |
| `self_update` | `bool` | `false` | Enable asynchronous updates via FreeRTOS tasks |
| `max_children` | `uint8_t` | 0 | Maximum number of child components (for hubs) |

**Sources**: [src/M5UnitComponent.hpp:41-50]()

### Component Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Unregistered: "Component constructed"
    
    Unregistered --> Registered: "Units.add(component, Wire)<br/>component.assign()<br/>_manager = this"
    
    Registered --> Initialized: "Units.begin()<br/>component->begin()<br/>_begun = true"
    
    Initialized --> Updating: "Units.update()"
    Updating --> Initialized: "update() completes<br/>_updated = true"
    
    Initialized --> SelfUpdating: "self_update = true<br/>FreeRTOS task"
    SelfUpdating --> SelfUpdating: "Task calls update()"
    
    note right of Unregistered
        _manager = nullptr
        _adapter = default
        _order = 0
    end note
    
    note right of Registered
        _manager != nullptr
        _adapter assigned
        _order = registerCount
    end note
    
    note right of Initialized
        _begun = true
        Hardware ready
    end note
```

**Sources**: [src/M5UnitComponent.hpp:571-579](), [src/M5UnitUnified.cpp:18-39](), [src/M5UnitUnified.cpp:124-134]()

The `_begun` flag ([src/M5UnitComponent.hpp:579]()) prevents multiple initialization. The manager only calls `update()` on components with `_begun == true` and `self_update == false` ([src/M5UnitUnified.cpp:140-141]()).

---

## Testing Infrastructure Integration

The architecture provides three test base classes ([src/googletest/test_template.hpp:56-226]()) that mirror the adapter hierarchy:

| Test Base Class | Protocol | Template Parameters |
|----------------|----------|-------------------|
| `ComponentTestBase<U, TP>` | I2C | Unit type, Parameter type |
| `GPIOComponentTestBase<U, TP>` | GPIO/RMT | Unit type, Parameter type |
| `UARTComponentTestBase<U, TP>` | UART | Unit type, Parameter type |

Each test class instantiates a `UnitUnified` manager and calls lifecycle methods in proper sequence ([src/googletest/test_template.hpp:86-100]()):

```cpp
virtual bool begin() {
    if (is_using_hal()) {
        // M5HAL path
        return Units.add(*unit, i2c_bus) && Units.begin();
    }
    // Arduino path
    return Units.add(*unit, Wire) && Units.begin();
}
```

The `test_periodic_measurement()` helper ([src/googletest/test_helper.hpp:23-74]()) validates that sensor update intervals match specifications, ensuring the architecture maintains precise timing for time-series data.

**Sources**: [src/googletest/test_template.hpp:56-226](), [src/googletest/test_helper.hpp:23-74]()

---

## Summary

The M5UnitUnified core architecture achieves protocol abstraction and lifecycle management through three key patterns:

1. **Component inheritance hierarchy** provides a unified interface for 40+ sensor types
2. **Adapter pattern with dual polymorphism** supports multiple hardware interfaces per protocol
3. **Shared ownership via std::shared_ptr** enables efficient hub topologies without bus contention

These patterns enable the library to support diverse M5Stack hardware (14 board types) while maintaining a consistent programming model across all communication protocols.

For implementation details, see:
- Component methods and properties → [Component System](#3.1)
- Manager orchestration logic → [UnitUnified Manager](#3.2)
- Protocol-specific adapters → [Adapter Pattern](#3.3)
- Hub device patterns → [Parent-Child Hierarchies](#3.4)
