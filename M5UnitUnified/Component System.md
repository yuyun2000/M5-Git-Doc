M5UnitUnified Component System

# Component System

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [src/M5UnitComponent.cpp](src/M5UnitComponent.cpp)
- [src/M5UnitComponent.hpp](src/M5UnitComponent.hpp)
- [src/M5UnitUnified.cpp](src/M5UnitUnified.cpp)
- [src/M5UnitUnified.hpp](src/M5UnitUnified.hpp)
- [src/m5_unit_component/adapter.hpp](src/m5_unit_component/adapter.hpp)
- [src/m5_unit_component/adapter_base.hpp](src/m5_unit_component/adapter_base.hpp)
- [src/m5_unit_component/adapter_gpio_v1.hpp](src/m5_unit_component/adapter_gpio_v1.hpp)
- [src/m5_unit_component/adapter_i2c.cpp](src/m5_unit_component/adapter_i2c.cpp)
- [src/m5_unit_component/types.hpp](src/m5_unit_component/types.hpp)

</details>



The Component System provides the base abstraction layer for all M5Stack unit devices in the M5UnitUnified library. The `m5::unit::Component` class defines the core lifecycle, properties, communication methods, and relationships that every unit implementation must support.

For information about managing multiple components centrally, see [UnitUnified Manager](#3.2). For details on communication abstractions, see [Adapter Pattern](#3.3). For parent-child hierarchies and hub units, see [Parent-Child Hierarchies](#3.4).

## Class Structure

The `Component` class serves as the abstract base class for all unit implementations. Each concrete unit (e.g., `UnitCO2`, `UnitHEART`, `UnitPaHub`) derives from `Component` and implements device-specific behavior.

```mermaid
classDiagram
    class Component {
        +component_config_t component_config()
        +void component_config(cfg)
        +bool begin()
        +void update(force)
        +const char* deviceName()
        +types::uid_t identifier()
        +types::attr_t attribute()
        +uint32_t order()
        +int16_t channel()
        +bool isRegistered()
        +uint8_t address()
        +Adapter* adapter()
        +bool assign(Wire/GPIO/UART/SPI)
        +bool add(Component, channel)
        +bool selectChannel(ch)
        #virtual const char* unit_device_name()
        #virtual types::uid_t unit_identifier()
        #virtual types::attr_t unit_attribute()
        #virtual bool in_periodic()
        #shared_ptr~Adapter~ ensure_adapter(ch)
        #error_t select_channel(ch)
        -UnitUnified* _manager
        -shared_ptr~Adapter~ _adapter
        -uint32_t _order
        -component_config_t _component_cfg
        -int16_t _channel
        -uint8_t _addr
        -bool _begun
        -Component* _parent
        -Component* _next
        -Component* _prev
        -Component* _child
    }
    
    class UnitUnified {
        +bool add(Component, Wire/GPIO/...)
        +bool begin()
        +void update(force)
        -vector~Component*~ _units
    }
    
    class Adapter {
        <<abstract>>
        +Type type()
        +error_t readWithTransaction()
        +error_t writeWithTransaction()
    }
    
    class UnitCO2 {
        +bool begin()
        +void update(force)
        #const char* unit_device_name()
        #types::uid_t unit_identifier()
    }
    
    class UnitPaHub {
        +bool begin()
        +void update(force)
        #shared_ptr~Adapter~ ensure_adapter(ch)
        #error_t select_channel(ch)
    }
    
    Component <|-- UnitCO2
    Component <|-- UnitPaHub
    Component "1" o-- "1" Adapter : owns via shared_ptr
    Component "1" --> "0..1" UnitUnified : registered with
    Component "1" o-- "0..*" Component : parent-child
    UnitUnified "1" o-- "0..*" Component : manages
```

**Sources:** [src/M5UnitComponent.hpp:37-588](), [src/M5UnitUnified.hpp:45-126]()

### Core Properties

Each Component maintains three static properties that must be defined in derived classes:

| Property | Type | Purpose |
|----------|------|---------|
| `uid` | `types::uid_t` (uint32_t) | Unique 32-bit identifier for the unit type |
| `attr` | `types::attr_t` (uint32_t) | Bitmask of attributes (I2C, GPIO, UART, SPI access) |
| `name` | `const char[]` | Human-readable device name string |

**Sources:** [src/M5UnitComponent.hpp:57-60](), [src/m5_unit_component/types.hpp:40-52]()

## Component Lifecycle

Components transition through well-defined states from construction to operation:

```mermaid
stateDiagram-v2
    [*] --> Constructed : new Component(addr)
    
    Constructed --> Assigned : assign(Wire/GPIO/UART/SPI)
    
    Assigned --> Registered : UnitUnified.add() or direct
    
    Registered --> Initialized : begin()
    
    Initialized --> Ready : begin() returns true
    Initialized --> Failed : begin() returns false
    
    Ready --> Updating : update() called
    
    Updating --> DataUpdated : _updated = true
    Updating --> Ready : _updated = false
    
    DataUpdated --> Ready : data consumed
    
    note right of Constructed
        Constructor:
        - Sets I2C address
        - Creates default Adapter
        - Initializes _adapter shared_ptr
    end note
    
    note right of Assigned
        assign() methods:
        - Replaces _adapter with typed adapter
        - I2C: AdapterI2C(Wire/Bus)
        - GPIO: AdapterGPIO(rx,tx)
        - UART: AdapterUART(Serial)
        - SPI: AdapterSPI(SPI,settings)
    end note
    
    note right of Registered
        Registration:
        - Sets _manager pointer
        - Assigns _order number
        - Recursively registers children
        - Shares adapter via shared_ptr
    end note
    
    note right of Ready
        Operational flags:
        - _begun = true
        - _updated flag
        - _latest timestamp
        - _periodic flag
    end note
```

**Sources:** [src/M5UnitComponent.hpp:37-588](), [src/M5UnitComponent.cpp:24-26](), [src/M5UnitUnified.cpp:143-153]()

### Constructor

The Component constructor accepts an optional I2C address and initializes core members:

```cpp
explicit Component(const uint8_t addr = 0x00);  // I2C address
```

Implementation creates a default `Adapter` and stores the address in `_addr`. The adapter is held as a `shared_ptr<Adapter>`, enabling efficient sharing in hub scenarios.

**Sources:** [src/M5UnitComponent.hpp:65](), [src/M5UnitComponent.cpp:24-26]()

### Assignment Phase

Before initialization, each component must be assigned a communication adapter using one of the `assign()` methods:

| Method | Signature | Adapter Created |
|--------|-----------|-----------------|
| I2C via Wire | `bool assign(TwoWire& wire)` | `AdapterI2C` with WireImpl |
| I2C via M5HAL | `bool assign(m5::hal::bus::Bus* bus)` | `AdapterI2C` with BusImpl |
| GPIO | `bool assign(int8_t rx_pin, int8_t tx_pin)` | `AdapterGPIO` |
| UART | `bool assign(HardwareSerial& serial)` | `AdapterUART` |
| SPI | `bool assign(SPIClass& spi, SPISettings& settings)` | `AdapterSPI` |

Each method validates the component's `attribute()` flags before creating the appropriate adapter. For example, I2C assignment checks `canAccessI2C()` which tests for `attribute::AccessI2C`.

**Sources:** [src/M5UnitComponent.hpp:223-235](), [src/M5UnitComponent.cpp:136-178]()

### Virtual Methods for Inheritance

Derived classes must implement pure virtual methods and may override lifecycle hooks:

```mermaid
graph LR
    subgraph "Pure Virtual (Required)"
        UDN["unit_device_name()"]
        UID["unit_identifier()"]
        UATTR["unit_attribute()"]
    end
    
    subgraph "Virtual (Override Optional)"
        BEGIN["begin()"]
        UPDATE["update(force)"]
        CATEGORY["unit_category()"]
        PERIODIC["in_periodic()"]
        ENSURE["ensure_adapter(ch)"]
        SELECT["select_channel(ch)"]
    end
    
    subgraph "Component Base Default"
        BEGIN_DEF["begin() { return true; }"]
        UPDATE_DEF["update(force) { }"]
        CATEGORY_DEF["unit_category() { return None; }"]
        PERIODIC_DEF["in_periodic() { return _periodic; }"]
        ENSURE_DEF["ensure_adapter(ch) { return _adapter; }"]
        SELECT_DEF["select_channel(ch) { return OK; }"]
    end
    
    UDN --> |"must implement"| UDN
    UID --> |"must implement"| UID
    UATTR --> |"must implement"| UATTR
    
    BEGIN --> BEGIN_DEF
    UPDATE --> UPDATE_DEF
    CATEGORY --> CATEGORY_DEF
    PERIODIC --> PERIODIC_DEF
    ENSURE --> ENSURE_DEF
    SELECT --> SELECT_DEF
```

**Sources:** [src/M5UnitComponent.hpp:96-114](), [src/M5UnitComponent.hpp:512-535]()

## Configuration System

The `component_config_t` structure provides common settings shared across all components:

```cpp
struct component_config_t {
    uint32_t clock{100000};        // Communication clock (Hz)
    uint32_t stored_size{1};       // Periodic measurement buffer size
    bool self_update{false};       // Manual vs managed update
    uint8_t max_children{0};       // Hub capacity
};
```

### Configuration Fields

| Field | Type | Default | Purpose |
|-------|------|---------|---------|
| `clock` | `uint32_t` | 100000 | Communication frequency in Hz (I2C/SPI/UART baud) |
| `stored_size` | `uint32_t` | 1 | CircularBuffer capacity for periodic measurement data |
| `self_update` | `bool` | false | If true, user manually calls `update()` (bypasses `UnitUnified.update()`) |
| `max_children` | `uint8_t` | 0 | Maximum child components (for hub units like PaHub) |

Configuration is accessed via getter/setter:

```cpp
component_config_t component_config();           // Get current config
void component_config(const component_config_t& cfg);  // Set config
```

**Sources:** [src/M5UnitComponent.hpp:43-94]()

## Properties and Accessors

Component provides read-only access to runtime state through accessor methods:

### Identity Properties

```cpp
const char* deviceName() const;      // Returns unit_device_name()
types::uid_t identifier() const;     // Returns unit_identifier()
types::attr_t attribute() const;     // Returns unit_attribute()
types::category_t category() const;  // Returns unit_category()
```

### Runtime State

```cpp
uint32_t order() const;              // Registration order (0 = not registered)
int16_t channel() const;             // Channel if connected to parent (-1 = none)
bool isRegistered() const;           // Registered with UnitUnified?
uint8_t address() const;             // I2C address
Adapter* adapter() const;            // Access to communication adapter
```

### Attribute Checks

Convenience methods test attribute bits:

```cpp
bool canAccessI2C() const;   // attribute() & attribute::AccessI2C
bool canAccessGPIO() const;  // attribute() & attribute::AccessGPIO
bool canAccessUART() const;  // attribute() & attribute::AccessUART
bool canAccessSPI() const;   // attribute() & attribute::AccessSPI
```

**Sources:** [src/M5UnitComponent.hpp:116-192](), [src/M5UnitComponent.cpp:47-65]()

## Adapter Integration

Components own their communication adapter via `std::shared_ptr<Adapter>`, enabling efficient sharing in parent-child hierarchies.

```mermaid
graph TB
    subgraph "Component Adapter Ownership"
        C1["Component _adapter<br/>shared_ptr~Adapter~"]
        A1["AdapterI2C<br/>refcount=1"]
        C1 --> |"owns"| A1
    end
    
    subgraph "Hub Scenario - Shared Adapter"
        HUB["UnitPaHub _adapter<br/>shared_ptr~Adapter~"]
        CHILD1["Child1 _adapter<br/>shared_ptr~Adapter~"]
        CHILD2["Child2 _adapter<br/>shared_ptr~Adapter~"]
        ADAPTER["AdapterI2C<br/>refcount=3"]
        
        HUB --> ADAPTER
        CHILD1 --> ADAPTER
        CHILD2 --> ADAPTER
    end
    
    subgraph "Adapter Assignment Methods"
        ASSIGN_WIRE["assign(TwoWire&)"]
        ASSIGN_BUS["assign(Bus*)"]
        ASSIGN_GPIO["assign(rx,tx)"]
        ASSIGN_UART["assign(Serial)"]
        ASSIGN_SPI["assign(SPI,settings)"]
    end
    
    ASSIGN_WIRE --> |"creates"| AdapterI2C_Wire["AdapterI2C<br/>WireImpl"]
    ASSIGN_BUS --> |"creates"| AdapterI2C_Bus["AdapterI2C<br/>BusImpl"]
    ASSIGN_GPIO --> |"creates"| AdapterGPIO_Impl["AdapterGPIO"]
    ASSIGN_UART --> |"creates"| AdapterUART_Impl["AdapterUART"]
    ASSIGN_SPI --> |"creates"| AdapterSPI_Impl["AdapterSPI"]
```

### Type-Safe Adapter Access

The `asAdapter<T>()` template method provides safe downcasting:

```cpp
template <class T>
auto asAdapter(Adapter::Type t) -> T*;

// Example usage:
auto i2c = component.asAdapter<AdapterI2C>(Adapter::Type::I2C);
if (i2c) {
    uint8_t addr = i2c->address();
}
```

**Sources:** [src/M5UnitComponent.hpp:166-182](), [src/M5UnitComponent.cpp:136-178]()

## Communication Methods

Component provides unified I2C read/write methods that delegate to the adapter:

### Transaction Methods

```cpp
// Raw read/write
error_t readWithTransaction(uint8_t* data, size_t len);
error_t writeWithTransaction(const uint8_t* data, size_t len, uint32_t exparam=1);

// Register-based operations (8-bit or 16-bit register addresses)
bool readRegister(Reg reg, uint8_t* rbuf, size_t len, uint32_t delayMillis, bool stop=true);
bool readRegister8(Reg reg, uint8_t& result, uint32_t delayMillis, bool stop=true);
bool readRegister16BE(Reg reg, uint16_t& result, uint32_t delayMillis, bool stop=true);
bool readRegister16LE(Reg reg, uint16_t& result, uint32_t delayMillis, bool stop=true);

bool writeRegister(Reg reg, const uint8_t* buf, size_t len, bool stop=true);
bool writeRegister8(Reg reg, uint8_t value, bool stop=true);
bool writeRegister16BE(Reg reg, uint16_t value, bool stop=true);
bool writeRegister16LE(Reg reg, uint16_t value, bool stop=true);
```

Before each transaction, `selectChannel()` is called to route through parent hierarchy:

```cpp
m5::hal::error::error_t Component::readWithTransaction(uint8_t* data, const size_t len)
{
    selectChannel(channel());  // Propagates up parent chain
    auto r = adapter()->readWithTransaction(data, len);
    return r;
}
```

**Sources:** [src/M5UnitComponent.hpp:347-441](), [src/M5UnitComponent.cpp:189-303]()

## Periodic Measurement Pattern

The `PeriodicMeasurementAdapter<Derived, MD>` CRTP class provides a common interface for units that collect periodic measurement data:

```mermaid
classDiagram
    class PeriodicMeasurementAdapter~Derived,MD~ {
        <<CRTP Interface>>
        +bool startPeriodicMeasurement(args...)
        +bool stopPeriodicMeasurement(args...)
        +size_t available()
        +bool empty()
        +bool full()
        +MD oldest()
        +MD latest()
        +void discard()
        +void flush()
        #virtual size_t available_periodic_measurement_data()
        #virtual bool empty_periodic_measurement_data()
        #virtual bool full_periodic_measurement_data()
        #virtual void discard_periodic_measurement_data()
        #virtual void flush_periodic_measurement_data()
    }
    
    class UnitSCD40 {
        +struct Data { ... }
        +bool start_periodic_measurement()
        +bool stop_periodic_measurement()
        #Data oldest_periodic_data()
        #Data latest_periodic_data()
        -unique_ptr~CircularBuffer~Data~~ _data
    }
    
    class Component {
        +bool inPeriodic()
        +bool updated()
        +elapsed_time_t updatedMillis()
        +elapsed_time_t interval()
        #bool _periodic
        #bool _updated
        #elapsed_time_t _latest
        #elapsed_time_t _interval
    }
    
    PeriodicMeasurementAdapter <|.. UnitSCD40 : implements CRTP
    Component <|-- UnitSCD40
```

### CRTP Requirements

Derived classes using this pattern must:

1. **Inherit from both** `Component` and `PeriodicMeasurementAdapter<Derived, MeasurementData>`
2. **Implement non-virtual methods**:
   - `MD oldest_periodic_data() const`
   - `MD latest_periodic_data() const`
   - `bool start_periodic_measurement(...)`
   - `bool stop_periodic_measurement()`
3. **Add data member**: `std::unique_ptr<m5::container::CircularBuffer<MD>> _data{}`
4. **Use helper macro**: `M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER(UnitClass, MeasurementData)`

### Buffer Management

The `CircularBuffer` capacity is controlled by `component_config_t::stored_size`. During `begin()`, derived classes allocate:

```cpp
_data = std::make_unique<m5::container::CircularBuffer<Data>>(stored_size());
```

**Sources:** [src/M5UnitComponent.hpp:590-757]()

## Helper Macros

The `M5_UNIT_COMPONENT_HPP_BUILDER` macro generates boilerplate code for derived classes:

```cpp
M5_UNIT_COMPONENT_HPP_BUILDER(ClassName, DEFAULT_I2C_ADDRESS)
```

This macro expands to:

```cpp
public:
    constexpr static uint8_t DEFAULT_ADDRESS{addr};
    static const types::uid_t uid;
    static const types::attr_t attr;
    static const char name[];
    
    ClassName(const ClassName&) = delete;
    ClassName& operator=(const ClassName&) = delete;
    ClassName(ClassName&&) noexcept = default;
    ClassName& operator=(ClassName&&) noexcept = default;

protected:
    inline virtual const char* unit_device_name() const override { return name; }
    inline virtual types::uid_t unit_identifier() const override { return uid; }
    inline virtual types::attr_t unit_attribute() const override { return attr; }
```

### Periodic Measurement Builder

The `M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER` macro implements the virtual methods required by `PeriodicMeasurementAdapter`:

```cpp
M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER(ClassName, MeasurementDataType)
```

This generates implementations of:
- `oldest_periodic_data()` / `latest_periodic_data()`
- `available_periodic_measurement_data()`
- `empty_periodic_measurement_data()` / `full_periodic_measurement_data()`
- `discard_periodic_measurement_data()` / `flush_periodic_measurement_data()`

**Sources:** [src/M5UnitComponent.hpp:693-757]()

## Parent-Child Relationship Support

Components support parent-child hierarchies for hub units. Basic relationship queries:

```cpp
bool hasParent() const;      // Connected to a parent unit?
bool hasSiblings() const;    // Other units on same parent?
bool hasChildren() const;    // Child units connected?
size_t childrenSize() const; // Number of children
Component* parent();         // Get parent pointer
Component* child(uint8_t ch); // Get child at channel
```

Child management:

```cpp
bool add(Component& c, int16_t channel);   // Attach child at channel
bool existsChild(uint8_t ch) const;        // Channel occupied?
bool selectChannel(uint8_t ch = 8);        // Route to channel
```

The internal sibling linked list is accessed via iterators:

```cpp
child_iterator childBegin() noexcept;
child_iterator childEnd() noexcept;

// Usage:
for (auto it = parent.childBegin(); it != parent.childEnd(); ++it) {
    // Process child component
}
```

For detailed information on hub topologies and adapter sharing, see [Parent-Child Hierarchies](#3.4).

**Sources:** [src/M5UnitComponent.hpp:237-336](), [src/M5UnitComponent.cpp:28-134]()

## Debug Information

Components provide formatted debug output via `debugInfo()`:

```cpp
virtual std::string debugInfo() const;
```

Output format includes:
- Device name
- Unique identifier (hex)
- Adapter details (type, address/pins, reference count)
- Channel number
- Parent status
- Children count / capacity

Example output:
```
[UnitCO2]:ID{0x12345678}:0xABCD1234:2 ADDR:61 CH:0 parent:1 children:0/0
```

**Sources:** [src/M5UnitComponent.hpp:342](), [src/M5UnitComponent.cpp:385-404]()
