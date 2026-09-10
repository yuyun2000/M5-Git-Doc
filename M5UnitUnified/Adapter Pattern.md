M5UnitUnified Adapter Pattern

# Adapter Pattern

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [library.json](library.json)
- [library.properties](library.properties)
- [src/M5UnitComponent.cpp](src/M5UnitComponent.cpp)
- [src/M5UnitComponent.hpp](src/M5UnitComponent.hpp)
- [src/M5UnitUnified.cpp](src/M5UnitUnified.cpp)
- [src/M5UnitUnified.hpp](src/M5UnitUnified.hpp)
- [src/m5_unit_component/adapter.cpp](src/m5_unit_component/adapter.cpp)
- [src/m5_unit_component/adapter.hpp](src/m5_unit_component/adapter.hpp)
- [src/m5_unit_component/adapter_base.hpp](src/m5_unit_component/adapter_base.hpp)
- [src/m5_unit_component/adapter_gpio_v1.hpp](src/m5_unit_component/adapter_gpio_v1.hpp)
- [src/m5_unit_component/adapter_i2c.cpp](src/m5_unit_component/adapter_i2c.cpp)
- [src/m5_unit_component/adapter_i2c.hpp](src/m5_unit_component/adapter_i2c.hpp)
- [src/m5_unit_component/adapter_spi.cpp](src/m5_unit_component/adapter_spi.cpp)
- [src/m5_unit_component/adapter_spi.hpp](src/m5_unit_component/adapter_spi.hpp)
- [src/m5_unit_component/pin.cpp](src/m5_unit_component/pin.cpp)
- [src/m5_unit_component/pin.hpp](src/m5_unit_component/pin.hpp)
- [src/m5_unit_component/types.hpp](src/m5_unit_component/types.hpp)

</details>



## Purpose and Scope

The Adapter Pattern in M5UnitUnified provides a unified abstraction layer for hardware communication protocols (I2C, GPIO, UART, SPI), enabling Components to communicate with devices without depending on specific hardware libraries. This pattern allows the library to support multiple backend implementations (Arduino Wire, M5HAL Bus, ESP-IDF drivers) through a single interface.

For information about how Components use adapters, see [Component System](#3.1). For protocol-specific implementation details, see [Communication Protocols](#4).

---

## Design Overview

The adapter architecture uses the **Pimpl (Pointer to Implementation)** pattern combined with polymorphism to achieve:

1. **Decoupling**: Components depend on abstract `Adapter` interface, not concrete hardware libraries
2. **Multiple Backends**: Each protocol supports different backend implementations (e.g., Arduino Wire vs M5HAL Bus for I2C)
3. **Shared Ownership**: Multiple components can share a single adapter via `std::shared_ptr` (critical for hub scenarios)
4. **Runtime Flexibility**: Backend selection happens at adapter creation time
5. **Type Safety**: Type enum and template-based casting prevent misuse

**Pimpl Pattern Structure**

```mermaid
classDiagram
    class Adapter {
        -Type _type
        -unique_ptr~Impl~ _impl
        +type() Type
        +readWithTransaction()
        +writeWithTransaction()
        +pinModeRX()
        +pinModeTX()
        +beginTransaction()
        +endTransaction()
    }
    
    class Impl {
        <<abstract>>
        +readWithTransaction() error_t
        +writeWithTransaction() error_t
        +generalCall() error_t
        +pinModeRX() error_t
        +pinModeTX() error_t
    }
    
    class AdapterI2C {
        +address() uint8_t
        +setAddress()
        +duplicate() Adapter*
    }
    
    class I2CImpl {
        #_addr uint8_t
        #_clock uint32_t
        +readWithTransaction() error_t
        +writeWithTransaction() error_t
    }
    
    class WireImpl {
        -TwoWire* _wire
        -int16_t _sda
        -int16_t _scl
        +readWithTransaction() error_t
        +writeWithTransaction() error_t
    }
    
    class BusImpl {
        -Bus* _bus
        -I2CMasterAccessConfig _access_cfg
        +readWithTransaction() error_t
        +writeWithTransaction() error_t
    }
    
    Adapter *-- Impl : owns via unique_ptr
    AdapterI2C --|> Adapter
    AdapterI2C *-- I2CImpl : uses
    I2CImpl --|> Impl
    WireImpl --|> I2CImpl
    BusImpl --|> I2CImpl
```

**Sources:** [src/m5_unit_component/adapter_base.hpp:10-253](), [src/m5_unit_component/adapter_i2c.hpp:10-247]()

---

## Adapter Base Class

The `Adapter` class provides the abstract interface for all communication protocols. It uses a nested `Impl` class to implement the Pimpl pattern.

### Type System

```mermaid
graph LR
    subgraph "Adapter::Type enum"
        Unknown["Unknown (0)"]
        I2C["I2C (1)"]
        GPIO["GPIO (2)"]
        UART["UART (3)"]
        SPI["SPI (4)"]
    end
    
    subgraph "Type Checking"
        asAdapter["Component::asAdapter&lt;T&gt;()"]
        type_check["if (adapter-&gt;type() == Type::I2C)"]
    end
    
    I2C --> asAdapter
    GPIO --> asAdapter
    UART --> asAdapter
    SPI --> asAdapter
    asAdapter --> type_check
```

**Sources:** [src/m5_unit_component/adapter_base.hpp:27-33]()

### Interface Methods

| Method Category | Methods | Return Type | Default Behavior |
|----------------|---------|-------------|------------------|
| **I2C R/W** | `readWithTransaction()`, `writeWithTransaction()`, `generalCall()` | `m5::hal::error::error_t` | `UNKNOWN_ERROR` |
| **GPIO RX** | `pinModeRX()`, `writeDigitalRX()`, `readDigitalRX()`, `writeAnalogRX()`, `readAnalogRX()`, `pulseInRX()` | `m5::hal::error::error_t` | `UNKNOWN_ERROR` |
| **GPIO TX** | `pinModeTX()`, `writeDigitalTX()`, `readDigitalTX()`, `writeAnalogTX()`, `readAnalogTX()`, `pulseInTX()` | `m5::hal::error::error_t` | `UNKNOWN_ERROR` |
| **Transaction** | `beginTransaction()`, `endTransaction()` | `void` | No-op |

All protocol-specific methods are defined in the base `Impl` class but return `UNKNOWN_ERROR` by default. Derived classes override only the methods relevant to their protocol.

**Sources:** [src/m5_unit_component/adapter_base.hpp:35-116]()

### Transaction Guard

The `transaction_guard` RAII helper manages begin/end transaction pairs:

```cpp
// From adapter_base.hpp:239-249
struct transaction_guard {
    explicit transaction_guard(Adapter* ad) : _ad{ad} {
        _ad->beginTransaction();
    }
    ~transaction_guard() {
        _ad->endTransaction();
    }
    Adapter* _ad{};
};
```

This ensures `endTransaction()` is always called, even if exceptions occur.

**Sources:** [src/m5_unit_component/adapter_base.hpp:239-249]()

---

## I2C Adapter Implementations

`AdapterI2C` provides two backend implementations for I2C communication.

### Implementation Class Hierarchy

```mermaid
classDiagram
    class Adapter {
        <<base>>
    }
    
    class AdapterI2C {
        -pin_backup_t _backupSCL
        -pin_backup_t _backupSDA
        +AdapterI2C(TwoWire&)
        +AdapterI2C(Bus*)
        +address() uint8_t
        +clock() uint32_t
        +duplicate() Adapter*
        +pushPin() bool
        +popPin() bool
    }
    
    class I2CImpl {
        #uint8_t _addr
        #uint32_t _clock
        +address() uint8_t
        +begin() bool
        +end() bool
        +wakeup() error_t
        +duplicate() I2CImpl*
    }
    
    class WireImpl {
        -TwoWire* _wire
        -int16_t _sda
        -int16_t _scl
        +getWire() TwoWire*
        +scl() int16_t
        +sda() int16_t
        +readWithTransaction() error_t
        +writeWithTransaction() error_t
    }
    
    class BusImpl {
        -Bus* _bus
        -I2CMasterAccessConfig _access_cfg
        +getBus() Bus*
        +readWithTransaction() error_t
        +writeWithTransaction() error_t
    }
    
    Adapter <|-- AdapterI2C
    AdapterI2C o-- I2CImpl
    I2CImpl <|-- WireImpl
    I2CImpl <|-- BusImpl
```

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:25-243]()

### WireImpl: Arduino TwoWire Backend

`WireImpl` wraps the standard Arduino `Wire` library:

**Pin Detection**: Uses GPIO register inspection to determine SDA/SCL pins

```cpp
// From adapter_i2c.cpp:65-72
AdapterI2C::WireImpl::WireImpl(TwoWire& wire, const uint8_t addr, const uint32_t clock)
    : AdapterI2C::I2CImpl(addr, clock), _wire(&wire)
{
    uint32_t w = (&wire != &Wire);
    _sda       = search_pin_number(idx_table[w][0]);
    _scl       = search_pin_number(idx_table[w][1]);
    M5_LIB_LOGI("I2C SDA:%d, SCL:%d", _sda, _scl);
}
```

The `search_pin_number()` function reads the `GPIO.func_in_sel_cfg` register array to determine which physical pins are assigned to I2C peripherals.

**Transaction Pattern**:

```cpp
// From adapter_i2c.cpp:106-122
m5::hal::error::error_t AdapterI2C::WireImpl::writeWithTransaction(
    const uint8_t reg, const uint8_t* data, const size_t len, const uint32_t stop)
{
    assert(_addr);
    _wire->setClock(_clock);
    
    _wire->beginTransmission(_addr);
    _wire->write(reg);
    if (data && len) {
        _wire->write(data, len);
    }
    auto ret = _wire->endTransmission(stop);
    return (ret == 0) ? m5::hal::error::error_t::OK : m5::hal::error::error_t::I2C_BUS_ERROR;
}
```

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:21-172]()

### BusImpl: M5HAL Backend

`BusImpl` wraps M5HAL's `m5::hal::bus::Bus` interface, which uses C++ Expected monad pattern for error handling:

```cpp
// From adapter_i2c.cpp:188-204
m5::hal::error::error_t AdapterI2C::BusImpl::readWithTransaction(uint8_t* data, const size_t len)
{
    if (_bus && data) {
        auto acc = _bus->beginAccess(_access_cfg);
        if (acc) {
            auto trans  = acc.value();
            auto result = trans->startRead().and_then([&trans, &data, &len]() {
                return trans->read(data, len).and_then([&trans](size_t&&) { 
                    return trans->stop(); 
                });
            });
            // Clean-up must be called
            auto eresult = this->_bus->endAccess(std::move(trans));
            return result.error_or(eresult);
        }
        return acc.error();
    }
    return m5::hal::error::error_t::INVALID_ARGUMENT;
}
```

The M5HAL API uses `and_then()` chaining to handle errors at each step of the transaction.

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:175-319]()

### I2C Adapter Creation Flow

```mermaid
sequenceDiagram
    participant C as "Component"
    participant A as "AdapterI2C"
    participant W as "WireImpl"
    participant B as "BusImpl"
    
    Note over C: Component::assign(TwoWire& wire)
    C->>A: new AdapterI2C(wire, addr, clock)
    A->>W: new WireImpl(wire, addr, clock)
    W->>W: search_pin_number() for SDA/SCL
    W-->>A: WireImpl instance
    A->>A: _impl.reset(WireImpl)
    A-->>C: std::shared_ptr<AdapterI2C>
    C->>C: _adapter = shared_ptr
    
    Note over C: Component::assign(Bus* bus)
    C->>A: new AdapterI2C(bus, addr, clock)
    A->>B: new BusImpl(bus, addr, clock)
    B->>B: Initialize _access_cfg
    B-->>A: BusImpl instance
    A->>A: _impl.reset(BusImpl)
    A-->>C: std::shared_ptr<AdapterI2C>
    C->>C: _adapter = shared_ptr
```

**Sources:** [src/M5UnitComponent.cpp:136-178](), [src/m5_unit_component/adapter_i2c.cpp:322-345]()

---

## GPIO Adapter Implementations

`AdapterGPIO` provides digital/analog I/O and pulse measurement via ESP-IDF's RMT peripheral. The library conditionally compiles either RMT v1 or v2 implementations based on ESP-IDF version.

### RMT Version Selection

```mermaid
graph TD
    Check{"M5_UNIT_UNIFIED_USING_RMT_V2<br/>defined?"}
    Check -->|Yes| V2["#include adapter_gpio_v2.hpp<br/>Uses driver/rmt_tx.h<br/>Uses driver/rmt_rx.h<br/>Channel auto-allocation<br/>DMA support"]
    Check -->|No| V1["#include adapter_gpio_v1.hpp<br/>Uses driver/rmt.h<br/>Manual channel bitmap<br/>Ring buffer for RX"]
    
    V2 --> Compile["AdapterGPIO with RMT v2 API"]
    V1 --> Compile
```

**Sources:** [src/m5_unit_component/adapter.hpp:17-21](), [src/M5UnitUnified.hpp:21-24]()

### Unified Configuration

The `gpio::adapter_config_t` structure provides a unified configuration interface for both RMT versions:

```mermaid
classDiagram
    class adapter_config_t {
        Mode mode
        rx_config_t rx
        tx_config_t tx
    }
    
    class config_t {
        <<base>>
        uint32_t tick_ns
        gpio_num_t gpio_num
        uint8_t mem_blocks
        bool invert_signal
        bool with_dma
    }
    
    class rx_config_t {
        uint16_t ring_buffer_size
        uint16_t filter_ticks_threshold
        uint16_t idle_ticks_threshold
        bool filter_enabled
    }
    
    class tx_config_t {
        uint16_t loop_count
        bool idle_output_enabled
        bool idle_level_high
        bool loop_enabled
    }
    
    adapter_config_t *-- rx_config_t
    adapter_config_t *-- tx_config_t
    rx_config_t --|> config_t
    tx_config_t --|> config_t
```

**Sources:** [src/m5_unit_component/types.hpp:78-111]()

### GPIO Mode Enumeration

| Mode | Value | Purpose |
|------|-------|---------|
| `Input` | 0 | Standard digital input |
| `Output` | 1 | Standard digital output |
| `Pullup` | 2 | Input with pull-up resistor |
| `InputPullup` | 3 | Same as Pullup |
| `Pulldown` | 4 | Input with pull-down resistor |
| `InputPulldown` | 5 | Same as Pulldown |
| `OpenDrain` | 6 | Open-drain output |
| `OutputOpenDrain` | 7 | Same as OpenDrain |
| `Analog` | 8 | Analog input/output |
| `RmtRX` | 0x80 | RMT receive mode |
| `RmtTX` | 0x81 | RMT transmit mode |
| `RmtRXTX` | 0x82 | RMT bidirectional mode |

**Sources:** [src/m5_unit_component/types.hpp:56-75]()

---

## UART Adapter Implementation

`AdapterUART` wraps Arduino's `HardwareSerial` for UART communication. Future versions will support M5HAL backends.

### UART Adapter Creation

```mermaid
sequenceDiagram
    participant C as "Component"
    participant A as "AdapterUART"
    participant S as "HardwareSerial"
    
    C->>C: canAccessUART() check
    C->>A: new AdapterUART(serial)
    A->>S: Store HardwareSerial* reference
    A-->>C: std::shared_ptr<AdapterUART>
    C->>C: _adapter = shared_ptr
    
    Note over C: Later: Component::begin()
    C->>A: readWithTransaction(buf, len)
    A->>S: serial->readBytes(buf, len)
    S-->>A: bytes_read
    A-->>C: error_t::OK or error
```

**Sources:** [src/M5UnitComponent.cpp:162-169]()

---

## SPI Adapter Implementation

`AdapterSPI` wraps Arduino's `SPIClass` with transaction management and CS pin handling.

### SPI Transaction Management

```mermaid
sequenceDiagram
    participant U as "User Code"
    participant A as "AdapterSPI"
    participant S as "SPIClass"
    participant G as "GPIO (CS)"
    
    U->>A: beginTransaction()
    A->>A: transaction_count++
    alt transaction_count == 1
        A->>S: spi->beginTransaction(settings)
        A->>G: digitalWrite(cs_pin, LOW)
    else nested call
        A->>A: Log error: "Don't nest!"
    end
    
    U->>A: writeWithTransaction(data, len)
    A->>S: spi->transferBytes(data, nullptr, len)
    
    U->>A: endTransaction()
    A->>A: transaction_count--
    alt transaction_count == 0
        A->>G: digitalWrite(cs_pin, HIGH)
        A->>S: spi->endTransaction()
    else still nested
        A->>A: Log error: "Don't nest!"
    end
```

The `transaction_count` static variable ensures proper nesting of SPI transactions and prevents accidental nested transactions.

**Sources:** [src/m5_unit_component/adapter_spi.cpp:19-105]()

### SPI Configuration

```cpp
// From adapter_spi.cpp:22-25
AdapterSPI::SPIClassImpl::SPIClassImpl(SPIClass& spi, const SPISettings& settings, const uint8_t cs)
    : AdapterSPI::SPIImpl(cs), _spi(&spi), _settings{settings}
{
}
```

The `SPISettings` object (from Arduino SPI library) encapsulates clock speed, bit order, and SPI mode. The CS pin is managed separately by the adapter.

**Sources:** [src/m5_unit_component/adapter_spi.hpp:22-114](), [src/m5_unit_component/adapter_spi.cpp:22-25]()

---

## Adapter Lifecycle

### Creation and Assignment

Components receive adapters through `assign()` methods, which create the appropriate adapter type based on the parameters:

```mermaid
stateDiagram-v2
    [*] --> Created: Component constructor
    Created --> Assigned: assign(Wire/Bus/GPIO/Serial/SPI)
    
    state Assigned {
        [*] --> AdapterCreated
        AdapterCreated --> StoredInComponent: _adapter = std::make_shared
    }
    
    Assigned --> Registered: UnitUnified::add()
    
    state Registered {
        [*] --> ParentAssigned
        ParentAssigned --> ChildrenShareAdapter: ensure_adapter(ch)
    }
    
    Registered --> Initialized: begin()
    Initialized --> Active: Communication ready
    
    note right of Registered
        Children share parent's adapter
        via std::shared_ptr
    end note
```

**Sources:** [src/M5UnitComponent.cpp:136-178]()

### Adapter Sharing in Hub Scenarios

When a hub unit (like PaHub) has children, the children share the hub's adapter:

```mermaid
sequenceDiagram
    participant U as "UnitUnified"
    participant P as "Parent (PaHub)"
    participant C as "Child Unit"
    participant A as "AdapterI2C"
    
    Note over U,P: UnitUnified::add(parent, wire)
    U->>P: assign(wire)
    P->>A: new AdapterI2C(wire, addr, clock)
    A-->>P: std::shared_ptr<Adapter>
    P->>P: _adapter = shared_ptr (use_count=1)
    
    Note over U,C: UnitUnified::add_children(parent)
    U->>P: ensure_adapter(child_channel)
    P->>P: select child-specific adapter if needed
    P-->>U: Return _adapter
    U->>C: _adapter = parent._adapter
    Note over C,A: use_count=2 (shared!)
    
    Note over C: During update()
    C->>C: selectChannel(channel)
    C->>P: parent->selectChannel(my_channel)
    P->>A: adapter->writeWithTransaction(...)
    A->>A: PaHub routes to correct channel
```

The `std::shared_ptr` reference counting ensures the adapter remains alive as long as any component references it.

**Sources:** [src/M5UnitUnified.cpp:118-141](), [src/M5UnitComponent.hpp:526-529]()

### Adapter Duplication

Some adapters support duplication for creating new instances with different addresses:

```cpp
// From adapter_i2c.cpp:348-359
Adapter* AdapterI2C::duplicate(const uint8_t addr)
{
    auto ptr = new AdapterI2C();
    if (ptr) {
        ptr->_impl.reset(impl()->duplicate(addr));
        if (ptr->_impl) {
            return ptr;
        }
        delete ptr;
    }
    M5_LIB_LOGE("Failed to duplicate");
    return nullptr;
}
```

This is used when a component needs to communicate with multiple I2C addresses but wants to reuse the same Wire/Bus backend.

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:348-359](), [src/m5_unit_component/adapter_base.hpp:143-146]()

---

## Type System and Safe Casting

### Type Identification

Each adapter has a `Type` enum value set at construction:

```cpp
// From adapter_i2c.cpp:323-327
AdapterI2C::AdapterI2C(TwoWire& wire, const uint8_t addr, const uint32_t clock)
    : Adapter(Adapter::Type::I2C, new AdapterI2C::WireImpl(wire, addr, clock))
{
    assert(_impl);
}
```

Components can check the adapter type before casting:

```cpp
// From M5UnitComponent.hpp:167-182
template <class T>
inline auto asAdapter(const Adapter::Type t) ->
    typename std::remove_cv<typename std::remove_pointer<T>::type>::type*
{
    using U = typename std::remove_cv<typename std::remove_pointer<T>::type>::type;
    static_assert(std::is_base_of<Adapter, U>::value, "T must be derived from Adapter");
    return (_adapter->type() == t) ? static_cast<U*>(_adapter.get()) : nullptr;
}
```

**Sources:** [src/M5UnitComponent.hpp:167-182]()

### Safe Adapter Casting Pattern

```mermaid
graph TD
    GetAdapter["Component::adapter()"] --> CheckType{"Type matches?"}
    
    CheckType -->|"Type::I2C"| CastI2C["asAdapter&lt;AdapterI2C&gt;(Type::I2C)"]
    CheckType -->|"Type::GPIO"| CastGPIO["asAdapter&lt;AdapterGPIO&gt;(Type::GPIO)"]
    CheckType -->|"Type::UART"| CastUART["asAdapter&lt;AdapterUART&gt;(Type::UART)"]
    CheckType -->|"Type::SPI"| CastSPI["asAdapter&lt;AdapterSPI&gt;(Type::SPI)"]
    CheckType -->|"Mismatch"| ReturnNull["return nullptr"]
    
    CastI2C --> UseI2C["Access I2C-specific methods:<br/>address(), clock(), duplicate()"]
    CastGPIO --> UseGPIO["Access GPIO-specific methods:<br/>rx_pin(), tx_pin()"]
    CastUART --> UseUART["Access UART-specific methods"]
    CastSPI --> UseSPI["Access SPI-specific methods:<br/>cs_pin()"]
```

Example usage from Component::changeAddress():

```cpp
// From M5UnitComponent.cpp:370-383
bool Component::changeAddress(const uint8_t addr)
{
    if (canAccessI2C() && m5::utility::isValidI2CAddress(addr)) {
        auto ad = asAdapter<AdapterI2C>(Adapter::Type::I2C);
        if (ad) {
            M5_LIB_LOGI("Change to address %x", addr);
            _addr = addr;
            ad->setAddress(addr);
            return true;
        }
    }
    return false;
}
```

**Sources:** [src/M5UnitComponent.cpp:370-383]()

---

## Summary Table

| Aspect | Implementation |
|--------|----------------|
| **Pattern** | Pimpl (Pointer to Implementation) + Polymorphism |
| **Ownership** | Component holds `std::shared_ptr<Adapter>` |
| **Pimpl Storage** | Adapter holds `std::unique_ptr<Impl>` |
| **Protocols** | I2C, GPIO, UART, SPI |
| **I2C Backends** | WireImpl (Arduino Wire), BusImpl (M5HAL Bus) |
| **GPIO Backends** | RMT v1 (driver/rmt.h), RMT v2 (driver/rmt_tx.h, driver/rmt_rx.h) |
| **UART Backends** | HardwareSerial (Arduino) |
| **SPI Backends** | SPIClass (Arduino) |
| **Type Safety** | `Adapter::Type` enum + `asAdapter<T>()` template |
| **Transaction Mgmt** | `beginTransaction()` / `endTransaction()` + RAII guard |
| **Error Handling** | `m5::hal::error::error_t` enum |
| **Adapter Sharing** | Hub scenarios via `shared_ptr` (use_count > 1) |

**Sources:** [src/m5_unit_component/adapter_base.hpp:10-253](), [src/m5_unit_component/adapter_i2c.hpp:10-247](), [src/m5_unit_component/adapter_gpio_v1.hpp:11-36](), [src/m5_unit_component/adapter_spi.hpp:11-118]()
