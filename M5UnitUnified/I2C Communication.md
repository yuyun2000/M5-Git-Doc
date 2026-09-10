M5UnitUnified I2C Communication

# I2C Communication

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



## Purpose and Scope

This document describes the I2C communication implementation in M5UnitUnified through the `AdapterI2C` class. It covers the dual-implementation pattern that abstracts Arduino's `TwoWire` and M5HAL's `Bus` interfaces, address and clock configuration, transaction methods, and pin management features. 

For information about the broader adapter pattern and how adapters integrate with components, see [Adapter Pattern](#3.3). For GPIO/RMT and UART communication, see [GPIO and RMT](#4.2) and [UART Communication](#4.3) respectively.

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:1-247]()

## Architecture Overview

The `AdapterI2C` class implements I2C communication through a three-layer Pimpl (Pointer to Implementation) pattern that enables runtime polymorphism between Arduino's TwoWire and M5HAL's Bus backends.

**Class Hierarchy: AdapterI2C Implementation Structure**

```mermaid
classDiagram
    class Adapter {
        <<adapter_base.hpp>>
        +Type type()
        +readWithTransaction(uint8_t*, size_t)
        +writeWithTransaction(uint8_t*, size_t, uint32_t)
        +generalCall(uint8_t*, size_t)
        #unique_ptr~Impl~ _impl
        #Type _type
    }
    
    class AdapterI2C {
        <<adapter_i2c.hpp>>
        +AdapterI2C(TwoWire&, uint8_t, uint32_t)
        +AdapterI2C(Bus*, uint8_t, uint32_t)
        +uint8_t address()
        +void setAddress(uint8_t)
        +uint32_t clock()
        +void setClock(uint32_t)
        +int16_t scl()
        +int16_t sda()
        +Adapter* duplicate(uint8_t)
        +bool begin()
        +bool end()
        +bool pushPin()
        +bool popPin()
        +I2CImpl* impl()
        #pin_backup_t _backupSCL
        #pin_backup_t _backupSDA
    }
    
    class I2CImpl {
        <<Adapter::Impl subclass>>
        +uint8_t address()
        +void setAddress(uint8_t)
        +uint32_t clock()
        +void setClock(uint32_t)
        +int16_t scl()
        +int16_t sda()
        +bool begin()
        +bool end()
        +error_t wakeup()
        +I2CImpl* duplicate(uint8_t)
        +TwoWire* getWire()
        +Bus* getBus()
        #uint8_t _addr
        #uint32_t _clock
    }
    
    class WireImpl {
        <<adapter_i2c.cpp:65-172>>
        +WireImpl(TwoWire&, uint8_t, uint32_t)
        +TwoWire* getWire()
        +int16_t scl()
        +int16_t sda()
        +bool begin()
        +bool end()
        +error_t readWithTransaction(uint8_t*, size_t)
        +error_t writeWithTransaction(uint8_t, uint8_t*, size_t, uint32_t)
        +error_t writeWithTransaction(uint16_t, uint8_t*, size_t, uint32_t)
        +I2CImpl* duplicate(uint8_t)
        +error_t generalCall(uint8_t*, size_t)
        +error_t wakeup()
        -TwoWire* _wire
        -int16_t _sda
        -int16_t _scl
    }
    
    class BusImpl {
        <<adapter_i2c.cpp:176-319>>
        +BusImpl(Bus*, uint8_t, uint32_t)
        +Bus* getBus()
        +void setClock(uint32_t)
        +I2CImpl* duplicate(uint8_t)
        +error_t readWithTransaction(uint8_t*, size_t)
        +error_t writeWithTransaction(uint8_t*, size_t, uint32_t)
        +error_t writeWithTransaction(uint8_t, uint8_t*, size_t, uint32_t)
        +error_t writeWithTransaction(uint16_t, uint8_t*, size_t, uint32_t)
        +error_t generalCall(uint8_t*, size_t)
        +error_t wakeup()
        -Bus* _bus
        -I2CMasterAccessConfig _access_cfg
    }
    
    class TwoWire {
        <<Arduino Wire.h>>
        +begin()
        +end()
        +setClock(uint32_t)
        +beginTransmission(uint8_t)
        +write(uint8_t)
        +write(uint8_t*, size_t)
        +uint8_t endTransmission(bool)
        +size_t requestFrom(uint8_t, size_t)
        +int read()
    }
    
    class Bus {
        <<M5HAL bus::Bus>>
        +expected~Transaction~ beginAccess(I2CMasterAccessConfig)
        +error_t endAccess(Transaction)
    }

    Adapter <|-- AdapterI2C : inherits
    AdapterI2C o-- I2CImpl : _impl unique_ptr
    Adapter.Impl <|-- I2CImpl : inherits
    I2CImpl <|-- WireImpl : inherits
    I2CImpl <|-- BusImpl : inherits
    WireImpl --> TwoWire : _wire*
    BusImpl --> Bus : _bus*
```

**Sources:** [src/m5_unit_component/adapter_base.hpp:10-253](), [src/m5_unit_component/adapter_i2c.hpp:10-247](), [src/m5_unit_component/adapter_i2c.cpp:1-399]()

## Dual Implementation Pattern

The `AdapterI2C` class supports two backend implementations selected at construction time. This design allows the same component code to work with either Arduino's `TwoWire` or M5HAL's `Bus` interface without modification.

### Implementation Selection Flow

**AdapterI2C Construction and Backend Selection**

```mermaid
graph TB
    subgraph Application["Application Layer"]
        AddWire["Units.add(unit, Wire)"]
        AddBus["Units.add(unit, bus)"]
    end
    
    subgraph UnitUnified["UnitUnified::add()"]
        AssignWire["unit.assign(TwoWire&)"]
        AssignBus["unit.assign(Bus*)"]
    end
    
    subgraph Component["Component::assign()"]
        CheckI2C["canAccessI2C() && _addr"]
        MakeWireAdapter["_adapter = make_shared~AdapterI2C~(wire, _addr, clock)"]
        MakeBusAdapter["_adapter = make_shared~AdapterI2C~(bus, _addr, clock)"]
    end
    
    subgraph AdapterConstruction["AdapterI2C Constructor"]
        WireConstructor["AdapterI2C::AdapterI2C(TwoWire&, uint8_t, uint32_t)<br/>adapter_i2c.cpp:323"]
        BusConstructor["AdapterI2C::AdapterI2C(Bus*, uint8_t, uint32_t)<br/>adapter_i2c.cpp:341"]
        CreateWireImpl["_impl.reset(new WireImpl(wire, addr, clock))"]
        CreateBusImpl["_impl.reset(new BusImpl(bus, addr, clock))"]
    end
    
    subgraph ImplLayer["Impl Layer Objects"]
        WireImplObj["WireImpl<br/>_wire: TwoWire*<br/>_addr: uint8_t<br/>_clock: uint32_t<br/>_sda: int16_t<br/>_scl: int16_t"]
        BusImplObj["BusImpl<br/>_bus: Bus*<br/>_addr: uint8_t<br/>_clock: uint32_t<br/>_access_cfg.i2c_addr = addr<br/>_access_cfg.freq = clock"]
    end
    
    subgraph HardwareLayer["Hardware API Calls"]
        WireAPI["Wire.setClock(freq)<br/>Wire.beginTransmission(addr)<br/>Wire.write(data, len)<br/>Wire.endTransmission(stop)<br/>Wire.requestFrom(addr, len)"]
        BusAPI["bus->beginAccess(cfg)<br/>trans->startWrite()<br/>trans->write(data, len)<br/>trans->stop()<br/>bus->endAccess(trans)"]
    end
    
    AddWire --> AssignWire
    AddBus --> AssignBus
    
    AssignWire --> CheckI2C
    AssignBus --> CheckI2C
    
    CheckI2C -->|true| MakeWireAdapter
    CheckI2C -->|true| MakeBusAdapter
    
    MakeWireAdapter --> WireConstructor
    MakeBusAdapter --> BusConstructor
    
    WireConstructor --> CreateWireImpl
    BusConstructor --> CreateBusImpl
    
    CreateWireImpl --> WireImplObj
    CreateBusImpl --> BusImplObj
    
    WireImplObj -.uses.-> WireAPI
    BusImplObj -.uses.-> BusAPI
```

**Sources:** [src/M5UnitUnified.cpp:41-58](), [src/M5UnitComponent.cpp:136-151](), [src/m5_unit_component/adapter_i2c.hpp:101-171](), [src/m5_unit_component/adapter_i2c.cpp:323-345]()

### WireImpl: Arduino TwoWire Backend

`WireImpl` wraps Arduino's `TwoWire` class (typically `Wire` or `Wire1`) and extracts SDA/SCL pin numbers from GPIO registers for pin backup/restore functionality.

**WireImpl Member Variables**

| Member | Type | Initialization | Purpose |
|--------|------|----------------|---------|
| `_wire` | `TwoWire*` | Constructor parameter | Pointer to Arduino Wire/Wire1 object |
| `_sda` | `int16_t` | `search_pin_number(I2CEXT0_SDA_IN_IDX)` | SDA pin number extracted from GPIO |
| `_scl` | `int16_t` | `search_pin_number(I2CEXT0_SCL_IN_IDX)` | SCL pin number extracted from GPIO |
| `_addr` | `uint8_t` | Constructor parameter | I2C device address (7-bit) |
| `_clock` | `uint32_t` | Constructor parameter | Bus clock frequency in Hz |

**Pin Number Extraction:**

WireImpl determines the SDA/SCL pin numbers by reading the GPIO input signal routing table (`GPIO.func_in_sel_cfg[]`), which maps I2C peripheral signals to physical GPIO pins. This enables pin backup functionality without requiring pin numbers to be passed explicitly.

**Transaction Patterns:**

**Write Transaction:**
```
_wire->setClock(_clock)
_wire->beginTransmission(_addr)
_wire->write(reg)  // optional register
_wire->write(data, len)
ret = _wire->endTransmission(stop)
return (ret == 0) ? OK : I2C_BUS_ERROR
```

**Read Transaction:**
```
if (_wire->requestFrom(_addr, len)) {
    for (i = 0; i < len; ++i) {
        data[i] = _wire->read()
    }
    return OK
}
return UNKNOWN_ERROR
```

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:101-137](), [src/m5_unit_component/adapter_i2c.cpp:23-172]()

### BusImpl: M5HAL Bus Backend

`BusImpl` wraps M5HAL's `Bus` interface using the monad-based transaction API with `m5::stl::expected` for error handling.

**BusImpl Member Variables**

| Member | Type | Initialization | Purpose |
|--------|------|----------------|---------|
| `_bus` | `m5::hal::bus::Bus*` | Constructor parameter | Pointer to M5HAL bus object |
| `_access_cfg` | `I2CMasterAccessConfig` | `{.i2c_addr=addr, .freq=clock}` | Pre-configured transaction settings |
| `_addr` | `uint8_t` | Inherited from `I2CImpl` | I2C device address (7-bit) |
| `_clock` | `uint32_t` | Inherited from `I2CImpl` | Bus clock frequency in Hz |

**I2CMasterAccessConfig Structure:**

The `_access_cfg` is initialized during construction and synchronized with `_addr` and `_clock`:
- `_access_cfg.i2c_addr = addr` - Device address for transactions
- `_access_cfg.freq = clock` - Bus frequency in Hz
- Updated automatically when `setClock()` is called

**Transaction Patterns with M5HAL Monad Chain:**

**Write Transaction:**
```cpp
auto acc = _bus->beginAccess(_access_cfg)
if (acc) {
    auto trans = acc.value()
    auto result = trans->startWrite()
        .and_then([&]() { return trans->write(&reg, 1); })
        .and_then([&](size_t&&) { return trans->write(data, len); })
        .and_then([&](size_t&&) { return trans->stop(); });
    auto eresult = _bus->endAccess(std::move(trans))
    return result.error_or(eresult)
}
return acc.error()
```

**Read Transaction:**
```cpp
auto acc = _bus->beginAccess(_access_cfg)
if (acc) {
    auto trans = acc.value()
    auto result = trans->startRead()
        .and_then([&]() { return trans->read(data, len); })
        .and_then([&](size_t&&) { return trans->stop(); });
    auto eresult = _bus->endAccess(std::move(trans))
    return result.error_or(eresult)
}
return acc.error()
```

The monad pattern ensures proper resource cleanup even if intermediate steps fail.

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:139-171](), [src/m5_unit_component/adapter_i2c.cpp:176-319]()

## Address Management

I2C device addresses are managed through the `I2CImpl` base class and can be modified at runtime or duplicated for multi-device scenarios.

### Address Configuration

```mermaid
graph LR
    Construction["AdapterI2C Construction<br/>addr parameter"]
    Storage["I2CImpl::_addr<br/>(uint8_t)"]
    Getter["address() const"]
    Setter["setAddress(uint8_t)"]
    Duplicate["duplicate(uint8_t addr)<br/>→ new AdapterI2C"]
    
    Construction --> Storage
    Storage --> Getter
    Setter --> Storage
    Storage --> Duplicate
```

**Key Methods:**

- `uint8_t address() const` - Returns current 7-bit I2C address [src/m5_unit_component/adapter_i2c.hpp:36-39]()
- `void setAddress(uint8_t addr)` - Changes device address [src/m5_unit_component/adapter_i2c.hpp:40-43]()
- `Adapter* duplicate(uint8_t addr)` - Creates new adapter instance with different address [src/m5_unit_component/adapter_i2c.hpp:218]()

### Address Usage in Transactions

Addresses are applied differently depending on implementation:

| Implementation | Address Application Point |
|----------------|---------------------------|
| **WireImpl** | `Wire.beginTransmission(_addr)` before each transaction |
| **BusImpl** | `_access_cfg.addr_or_filenum = addr` in configuration structure |

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:27-97]()

## Clock Configuration

The I2C bus clock frequency can be configured at construction or modified at runtime. Default is 100 kHz.

### Clock Frequency Management

```mermaid
graph TB
    Construction["Constructor Parameters<br/>uint32_t clock"]
    
    subgraph "Storage & Access"
        ImplStorage["I2CImpl::_clock<br/>(uint32_t)"]
        GetClock["clock() const<br/>→ uint32_t"]
        SetClock["setClock(uint32_t)"]
    end
    
    subgraph "Implementation-Specific Updates"
        WireUpdate["WireImpl<br/>No runtime update<br/>(require Wire.begin())"]
        BusUpdate["BusImpl<br/>_access_cfg.freq = clock"]
    end
    
    Construction --> ImplStorage
    ImplStorage --> GetClock
    SetClock --> ImplStorage
    SetClock --> WireUpdate
    SetClock --> BusUpdate
```

**Typical Clock Values:**

| Speed Mode | Frequency | Common Usage |
|------------|-----------|--------------|
| Standard | 100 kHz | Legacy sensors, low-speed devices |
| Fast | 400 kHz | Most M5Stack units (default in examples) |
| Fast Plus | 1 MHz | High-speed sensors |

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:45-53](), [src/m5_unit_component/adapter_i2c.hpp:147-151](), [src/googletest/test_template.hpp:52]()

## Transaction Methods

The `AdapterI2C` class provides multiple transaction methods, forwarded from `Adapter` to the `_impl` pointer, which is either `WireImpl` or `BusImpl`.

**Transaction Method Call Flow**

```mermaid
graph LR
    subgraph Component["Component Layer"]
        CompRead["component->readWithTransaction(data, len)"]
        CompWrite["component->writeWithTransaction(reg, data, len, stop)"]
    end
    
    subgraph ComponentImpl["Component::*WithTransaction()"]
        SelectCh["selectChannel(channel())"]
        AdapterCall["adapter()->*WithTransaction(...)"]
    end
    
    subgraph AdapterBase["Adapter Base"]
        AdapterRead["Adapter::readWithTransaction(data, len)"]
        AdapterWrite["Adapter::writeWithTransaction(...)"]
        ImplCall["_impl->*WithTransaction(...)"]
    end
    
    subgraph ImplLayer["I2CImpl Subclass"]
        WireRead["WireImpl::readWithTransaction()"]
        WireWrite["WireImpl::writeWithTransaction()"]
        BusRead["BusImpl::readWithTransaction()"]
        BusWrite["BusImpl::writeWithTransaction()"]
    end
    
    CompRead --> SelectCh
    CompWrite --> SelectCh
    SelectCh --> AdapterCall
    
    AdapterCall --> AdapterRead
    AdapterCall --> AdapterWrite
    
    AdapterRead --> ImplCall
    AdapterWrite --> ImplCall
    
    ImplCall -.WireImpl path.-> WireRead
    ImplCall -.WireImpl path.-> WireWrite
    ImplCall -.BusImpl path.-> BusRead
    ImplCall -.BusImpl path.-> BusWrite
```

**Transaction Method Variants**

| Method Signature | Purpose | Register Size |
|------------------|---------|---------------|
| `readWithTransaction(uint8_t* data, size_t len)` | Read data without register | N/A |
| `writeWithTransaction(const uint8_t* data, size_t len, uint32_t stop)` | Write raw data | N/A |
| `writeWithTransaction(uint8_t reg, const uint8_t* data, size_t len, uint32_t stop)` | Write to 8-bit register | 1 byte |
| `writeWithTransaction(uint16_t reg, const uint8_t* data, size_t len, uint32_t stop)` | Write to 16-bit register | 2 bytes (big-endian) |
| `generalCall(const uint8_t* data, size_t len)` | Broadcast to all devices | Address 0x00 |
| `wakeup()` | Send wakeup signal | Address-specific |

All methods return `m5::hal::error::error_t`.

**Sources:** [src/M5UnitComponent.cpp:189-200](), [src/m5_unit_component/adapter_base.hpp:157-179](), [src/m5_unit_component/adapter_i2c.cpp:87-171]()

### Read Transaction Implementation

**Method Signature:**
```cpp
m5::hal::error::error_t readWithTransaction(uint8_t* data, const size_t len)
```

**WireImpl Implementation (adapter_i2c.cpp:87-98):**

```cpp
m5::hal::error::error_t WireImpl::readWithTransaction(uint8_t* data, const size_t len)
{
    assert(_addr);
    if (data && _wire->requestFrom(_addr, len)) {
        auto count = std::min(len, (size_t)_wire->available());
        for (size_t i = 0; i < count; ++i) {
            data[i] = (uint8_t)_wire->read();
        }
        return (count == len) ? m5::hal::error::error_t::OK : m5::hal::error::error_t::I2C_BUS_ERROR;
    }
    return m5::hal::error::error_t::UNKNOWN_ERROR;
}
```

- `requestFrom(_addr, len)` sends I2C read request with implicit STOP
- Reads available bytes up to requested length
- Returns `I2C_BUS_ERROR` if fewer bytes than expected

**BusImpl Implementation (adapter_i2c.cpp:188-204):**

```cpp
m5::hal::error::error_t BusImpl::readWithTransaction(uint8_t* data, const size_t len)
{
    if (_bus && data) {
        auto acc = _bus->beginAccess(_access_cfg);
        if (acc) {
            auto trans = acc.value();
            auto result = trans->startRead().and_then([&trans, &data, &len]() {
                return trans->read(data, len).and_then([&trans](size_t&&) { 
                    return trans->stop(); 
                });
            });
            auto eresult = this->_bus->endAccess(std::move(trans));
            return result.error_or(eresult);
        }
        return acc.error();
    }
    return m5::hal::error::error_t::INVALID_ARGUMENT;
}
```

- Uses M5HAL expected monad chain: `beginAccess` → `startRead` → `read` → `stop` → `endAccess`
- `endAccess()` must always be called for cleanup

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:87-98](), [src/m5_unit_component/adapter_i2c.cpp:188-204]()

### Write Transaction Implementations

The `AdapterI2C` class supports three write patterns, each overloaded for 8-bit register, 16-bit register, or no register.

#### 1. Data-Only Write

**WireImpl Implementation (adapter_i2c.cpp:100-104):**
```cpp
m5::hal::error::error_t WireImpl::writeWithTransaction(const uint8_t* data, const size_t len,
                                                       const uint32_t stop)
{
    return write_with_transaction(_addr, data, len, stop);
}
```

Calls internal helper `write_with_transaction(_addr, data, len, stop)` which performs:
```
Wire.setClock(_clock)
Wire.beginTransmission(_addr)
Wire.write(data, len)
ret = Wire.endTransmission(stop)
```

**BusImpl Implementation (adapter_i2c.cpp:206-225):**
Uses M5HAL monad chain with optional STOP condition.

#### 2. 8-bit Register Write

**WireImpl Implementation (adapter_i2c.cpp:106-122):**
```cpp
m5::hal::error::error_t WireImpl::writeWithTransaction(const uint8_t reg, const uint8_t* data,
                                                       const size_t len, const uint32_t stop)
{
    assert(_addr);
    _wire->setClock(_clock);
    _wire->beginTransmission(_addr);
    _wire->write(reg);  // 1-byte register
    if (data && len) {
        _wire->write(data, len);
    }
    auto ret = _wire->endTransmission(stop);
    return (ret == 0) ? m5::hal::error::error_t::OK : m5::hal::error::error_t::I2C_BUS_ERROR;
}
```

Writes register byte, then optional data payload, then conditional STOP.

#### 3. 16-bit Register Write

**WireImpl Implementation (adapter_i2c.cpp:124-141):**
```cpp
m5::hal::error::error_t WireImpl::writeWithTransaction(const uint16_t reg, const uint8_t* data,
                                                       const size_t len, const uint32_t stop)
{
    assert(_addr);
    _wire->setClock(_clock);
    m5::types::big_uint16_t r(reg);  // Convert to big-endian
    _wire->beginTransmission(_addr);
    _wire->write(r.data(), r.size());  // Write 2 bytes MSB first
    if (data && len) {
        _wire->write(data, len);
    }
    auto ret = _wire->endTransmission(stop);
    return (ret == 0) ? m5::hal::error::error_t::OK : m5::hal::error::error_t::I2C_BUS_ERROR;
}
```

Uses `m5::types::big_uint16_t` to ensure big-endian byte order (MSB first).

**Stop Condition Parameter:**
- `0` or `false` - Do not send STOP (repeated start scenario)
- Non-zero or `true` - Send STOP after transaction

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:100-141](), [src/m5_unit_component/adapter_i2c.cpp:206-281]()

### Special Transaction Methods

#### General Call

Broadcasts data to all I2C devices on the bus using the general call address (0x00).

**WireImpl Implementation (adapter_i2c.cpp:148-151):**
```cpp
m5::hal::error::error_t WireImpl::generalCall(const uint8_t* data, const size_t len)
{
    return write_with_transaction(0x00, data, len, true);
}
```

**BusImpl Implementation (adapter_i2c.cpp:283-288):**
```cpp
m5::hal::error::error_t BusImpl::generalCall(const uint8_t* data, const size_t len)
{
    m5::hal::bus::I2CMasterAccessConfig gcfg = _access_cfg;
    gcfg.i2c_addr = 0x00;
    return write_with_transaction(gcfg, data, len, true);
}
```

Creates temporary config with address 0x00 for broadcast.

#### Wakeup

Sends a wakeup pulse to the device (write with no data, typically to exit low-power mode).

**WireImpl Implementation (adapter_i2c.cpp:153-156):**
```cpp
m5::hal::error::error_t WireImpl::wakeup()
{
    return write_with_transaction(_addr, nullptr, 0, true);
}
```

Writes nothing but sends START + address + STOP sequence.

**BusImpl Implementation (adapter_i2c.cpp:290-293):**
```cpp
m5::hal::error::error_t BusImpl::wakeup()
{
    return write_with_transaction(_access_cfg, nullptr, 0, true);
}
```

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:148-156](), [src/m5_unit_component/adapter_i2c.cpp:283-293]()

## Pin Management

The `AdapterI2C` class includes temporary pin backup and restore functionality for scenarios requiring GPIO reconfiguration during I2C operations.

### Pin Backup Mechanism

```mermaid
sequenceDiagram
    participant Component
    participant AdapterI2C
    participant pin_backup_t
    participant GPIO_Registers
    
    Component->>AdapterI2C: pushPin()
    AdapterI2C->>AdapterI2C: Get SCL/SDA pin numbers
    AdapterI2C->>pin_backup_t: Construct _backupSCL(scl_pin)
    pin_backup_t->>GPIO_Registers: Read & save GPIO registers
    AdapterI2C->>pin_backup_t: Construct _backupSDA(sda_pin)
    pin_backup_t->>GPIO_Registers: Read & save GPIO registers
    
    Note over Component,GPIO_Registers: Temporary GPIO reconfiguration
    
    Component->>AdapterI2C: popPin()
    AdapterI2C->>pin_backup_t: Restore _backupSCL
    pin_backup_t->>GPIO_Registers: Write saved register values
    AdapterI2C->>pin_backup_t: Restore _backupSDA
    pin_backup_t->>GPIO_Registers: Write saved register values
```

**Members:**
- `gpio::pin_backup_t _backupSCL{-1}` - Stores SCL pin configuration
- `gpio::pin_backup_t _backupSDA{-1}` - Stores SDA pin configuration

**Methods:**
- `bool pushPin()` - Backs up current pin configuration [src/m5_unit_component/adapter_i2c.hpp:232]()
- `bool popPin()` - Restores backed-up pin configuration [src/m5_unit_component/adapter_i2c.hpp:233]()

The `pin_backup_t` class captures GPIO register state and restores it on destruction or explicit restore. This is useful for units that temporarily reconfigure pins for non-I2C operations.

**Sources:** [src/m5_unit_component/adapter_i2c.hpp:232-243](), [src/m5_unit_component/pin.hpp]()

## Initialization and Lifecycle

The `AdapterI2C` initialization differs between implementations and requires coordination with the underlying communication interface.

### Initialization Flow

```mermaid
graph TB
    subgraph "Application Layer"
        AppBegin["Application calls<br/>Units.add(unit, Wire/Bus)"]
    end
    
    subgraph "AdapterI2C Construction"
        CreateWire["AdapterI2C(TwoWire&, addr, clock)<br/>→ new WireImpl"]
        CreateBus["AdapterI2C(Bus*, addr, clock)<br/>→ new BusImpl"]
    end
    
    subgraph "Pre-Initialization Requirements"
        WireInit["Wire.begin(sda, scl, freq)<br/>MUST be called before"]
        BusInit["Bus already configured<br/>via M5HAL system"]
    end
    
    subgraph "Component Lifecycle"
        ComponentBegin["Component::begin()<br/>Called by Units.begin()"]
        AdapterBegin["adapter->begin()<br/>(Optional verification)"]
    end
    
    AppBegin --> CreateWire
    AppBegin --> CreateBus
    
    WireInit -.prerequisite.-> CreateWire
    BusInit -.prerequisite.-> CreateBus
    
    CreateWire --> ComponentBegin
    CreateBus --> ComponentBegin
    ComponentBegin --> AdapterBegin
```

### WireImpl Initialization

**Prerequisites:**
- `Wire.begin(sda_pin, scl_pin, frequency)` must be called **before** creating `AdapterI2C`
- Typically done in application setup after `M5.begin()`

**Example from Test Framework:**
```cpp
// From test_template.hpp:40-52
auto pin_num_sda = M5.getPin(m5::pin_name_t::port_a_sda);
auto pin_num_scl = M5.getPin(m5::pin_name_t::port_a_scl);
TwoWire* w[2] = {&Wire, &Wire1};
w[WNUM]->begin(pin_num_sda, pin_num_scl, FREQ);

// Later: AdapterI2C created
Units.add(*unit, Wire);  // Creates WireImpl internally
```

**Sources:** [src/googletest/test_template.hpp:38-53]()

### BusImpl Initialization

**Prerequisites:**
- M5HAL bus must be configured via `m5::hal::bus::i2c::getBus(I2CBusConfig)`
- Bus configuration includes SDA/SCL pins, frequency, and other parameters

**Example from Test Framework:**
```cpp
// From test_template.hpp:90-96
m5::hal::bus::I2CBusConfig i2c_cfg;
i2c_cfg.pin_sda = m5::hal::gpio::getPin(pin_num_sda);
i2c_cfg.pin_scl = m5::hal::gpio::getPin(pin_num_scl);
auto i2c_bus = m5::hal::bus::i2c::getBus(i2c_cfg);

// AdapterI2C created with bus
Units.add(*unit, i2c_bus.value());  // Creates BusImpl internally
```

**Sources:** [src/googletest/test_template.hpp:88-96]()

## Adapter Duplication

The `duplicate(uint8_t addr)` method creates a new `AdapterI2C` instance that shares the same underlying Wire/Bus but uses a different device address. This is essential for hub components that multiplex multiple I2C devices.

**Adapter Duplication Flow for Hub Components**

```mermaid
graph TB
    subgraph Parent["Parent Hub Component"]
        ParentAdapter["shared_ptr~AdapterI2C~<br/>_addr = 0x70<br/>WireImpl(_wire = &Wire)"]
    end
    
    subgraph Duplication["Component::ensure_adapter(ch)"]
        EnsureCall["hub->ensure_adapter(channel)"]
        DuplicateCall["_adapter->duplicate(child_addr)"]
        ImplDuplicate["impl()->duplicate(child_addr)"]
        CreateImpl["new WireImpl(_wire, child_addr, _clock)"]
        WrapAdapter["new AdapterI2C()<br/>ptr->_impl.reset(new_impl)"]
    end
    
    subgraph Children["Child Components"]
        Child1["shared_ptr~AdapterI2C~<br/>_addr = 0x38<br/>WireImpl(_wire = &Wire)"]
        Child2["shared_ptr~AdapterI2C~<br/>_addr = 0x44<br/>WireImpl(_wire = &Wire)"]
    end
    
    subgraph SharedResource["Shared Resource"]
        SharedWire["TwoWire Wire<br/>Single physical I2C bus"]
    end
    
    ParentAdapter --> EnsureCall
    EnsureCall --> DuplicateCall
    DuplicateCall --> ImplDuplicate
    ImplDuplicate --> CreateImpl
    CreateImpl --> WrapAdapter
    WrapAdapter --> Child1
    WrapAdapter --> Child2
    
    ParentAdapter -.shares.-> SharedWire
    Child1 -.shares.-> SharedWire
    Child2 -.shares.-> SharedWire
```

**AdapterI2C::duplicate() Implementation (adapter_i2c.cpp:347-359):**

```cpp
Adapter* AdapterI2C::duplicate(const uint8_t addr)
{
    auto ptr = new AdapterI2C();  // Empty adapter
    if (ptr) {
        ptr->_impl.reset(impl()->duplicate(addr));  // Duplicate impl with new addr
        if (ptr->_impl) {
            return ptr;
        }
        delete ptr;
    }
    M5_LIB_LOGE("Failed to duplicate");
    return nullptr;
}
```

**WireImpl::duplicate() Implementation (adapter_i2c.cpp:143-146):**

```cpp
AdapterI2C::I2CImpl* WireImpl::duplicate(const uint8_t addr)
{
    return new WireImpl(*_wire, addr, _clock);  // Same Wire, new address
}
```

**BusImpl::duplicate() Implementation (adapter_i2c.cpp:183-186):**

```cpp
AdapterI2C::I2CImpl* BusImpl::duplicate(const uint8_t addr)
{
    return new BusImpl(_bus, addr, _clock);  // Same Bus, new address
}
```

Each duplicate:
- Shares the same `_wire` or `_bus` pointer (no additional I2C bus initialization)
- Has independent `_addr` for different device access
- Has independent `_clock` setting (though usually same)
- Has independent pin backup state

**Use Cases:**
- **PaHub/PaHub2**: Multiplexes 6 I2C channels, each child shares parent's adapter with channel-specific addressing
- **Multi-sensor systems**: Multiple sensors on same I2C bus with different addresses

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:143-146](), [src/m5_unit_component/adapter_i2c.cpp:183-186](), [src/m5_unit_component/adapter_i2c.cpp:347-359](), [src/M5UnitComponent.hpp:526-529]()

## Error Handling

All transaction methods return `m5::hal::error::error_t` enum for consistent error reporting.

**Common M5HAL Error Codes**

| Error Code | Typical Meaning |
|------------|-----------------|
| `m5::hal::error::error_t::OK` | Transaction successful |
| `m5::hal::error::error_t::I2C_BUS_ERROR` | I2C bus error (NACK, arbitration loss, etc.) |
| `m5::hal::error::error_t::TIMEOUT_ERROR` | Device timeout / no ACK |
| `m5::hal::error::error_t::INVALID_ARGUMENT` | Null pointer or invalid parameter |
| `m5::hal::error::error_t::UNKNOWN_ERROR` | Unspecified error |

**WireImpl Error Mapping (adapter_i2c.cpp:117-121):**

`Wire.endTransmission()` returns Arduino error codes which WireImpl maps to M5HAL errors:

```cpp
auto ret = _wire->endTransmission(stop);
if (ret) {
    M5_LIB_LOGE("%d endTransmission stop:%d", ret, stop);
}
return (ret == 0) ? m5::hal::error::error_t::OK : m5::hal::error::error_t::I2C_BUS_ERROR;
```

**Arduino Wire Error Codes → M5HAL Mapping:**

| Arduino `endTransmission()` | M5HAL Error |
|-----------------------------|-------------|
| `0` - Success | `OK` |
| `1` - Data too long | `I2C_BUS_ERROR` |
| `2` - NACK on address | `I2C_BUS_ERROR` |
| `3` - NACK on data | `I2C_BUS_ERROR` |
| `4` - Other error | `I2C_BUS_ERROR` |

WireImpl simplifies Arduino's 5 error states to binary OK/ERROR for consistency.

**BusImpl Error Handling:**

BusImpl directly returns M5HAL error codes from the transaction monad chain. The `expected` monad propagates the first error encountered:

```cpp
auto result = trans->startRead()
    .and_then([&]() { return trans->read(data, len); })
    .and_then([&](size_t&&) { return trans->stop(); });
return result.error_or(eresult);
```

If any step fails, the chain short-circuits and returns the error.

**Sources:** [src/m5_unit_component/adapter_i2c.cpp:87-171](), [src/m5_unit_component/adapter_i2c.cpp:188-319]()

## Usage Examples

### Basic Usage with Arduino Wire

```cpp
// Application setup (typical example pattern)
#include <M5Unified.h>
#include <M5UnitUnified.h>
#include <M5UnitUnifiedENV.h>

void setup() {
    M5.begin();
    
    // Initialize Wire with M5Stack port pins
    auto pin_sda = M5.getPin(m5::pin_name_t::port_a_sda);
    auto pin_scl = M5.getPin(m5::pin_name_t::port_a_scl);
    Wire.begin(pin_sda, pin_scl, 400000U);  // 400 kHz
    
    // Create component - AdapterI2C(WireImpl) created internally
    auto unit = new m5::unit::UnitSCD40();
    Units.add(*unit, Wire);  // WireImpl with Wire reference
    Units.begin();
}
```

### Usage with M5HAL Bus

```cpp
// Using M5HAL bus backend
#include <M5Unified.h>
#include <M5UnitUnified.h>
#include <M5HAL.hpp>

void setup() {
    M5.begin();
    
    // Configure M5HAL I2C bus
    auto pin_sda = M5.getPin(m5::pin_name_t::port_a_sda);
    auto pin_scl = M5.getPin(m5::pin_name_t::port_a_scl);
    
    m5::hal::bus::I2CBusConfig cfg;
    cfg.pin_sda = m5::hal::gpio::getPin(pin_sda);
    cfg.pin_scl = m5::hal::gpio::getPin(pin_scl);
    cfg.freq_hz = 400000;
    
    auto bus = m5::hal::bus::i2c::getBus(cfg);
    
    // Create component - AdapterI2C(BusImpl) created internally
    auto unit = new m5::unit::UnitSCD40();
    Units.add(*unit, bus.value());  // BusImpl with Bus pointer
    Units.begin();
}
```

### Runtime Address Change

```cpp
// Changing device address at runtime
auto adapter = static_cast<m5::unit::AdapterI2C*>(unit->adapter());
adapter->setAddress(0x62);  // Change from default to alternate address

// Reading/writing still uses new address
unit->update();
```

### Clock Frequency Adjustment

```cpp
// Adjusting clock speed for specific device
auto adapter = static_cast<m5::unit::AdapterI2C*>(unit->adapter());
adapter->setClock(100000U);  // Reduce to 100 kHz for sensitive device

// Note: WireImpl requires Wire.begin() to be called again
// BusImpl updates _access_cfg.freq automatically
```

**Sources:** [src/googletest/test_template.hpp:86-100](), [src/m5_unit_component/adapter_i2c.hpp:174-179]()
