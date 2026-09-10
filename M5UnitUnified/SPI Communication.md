M5UnitUnified SPI Communication

# SPI Communication

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [library.json](library.json)
- [library.properties](library.properties)
- [platformio.ini](platformio.ini)
- [src/m5_unit_component/adapter_i2c.hpp](src/m5_unit_component/adapter_i2c.hpp)
- [src/m5_unit_component/adapter_spi.cpp](src/m5_unit_component/adapter_spi.cpp)
- [src/m5_unit_component/adapter_spi.hpp](src/m5_unit_component/adapter_spi.hpp)

</details>



## Purpose and Scope

This document describes the SPI communication adapter (`AdapterSPI`) in M5UnitUnified, which abstracts SPI hardware communication for M5Stack units. The adapter currently uses Arduino's `SPIClass` and follows the same adapter pattern as other communication protocols. For I2C communication, see [I2C Communication](#4.1). For GPIO-based protocols, see [GPIO and RMT](#4.2). For UART communication, see [UART Communication](#4.3).

## Overview

`AdapterSPI` provides a unified interface for SPI communication with M5Stack units. It wraps Arduino's `SPIClass`, manages SPI transactions, and handles chip select (CS) pin control. The implementation uses the Pimpl pattern to hide implementation details and follows the same architectural approach as `AdapterI2C` and other communication adapters.

**Key Features:**
- Arduino `SPIClass` backend support
- Automatic SPI transaction management
- CS pin control with transaction bracketing
- Support for 8-bit and 16-bit register addressing
- Bulk read/write operations
- Future M5HAL integration planned

Sources: [src/m5_unit_component/adapter_spi.hpp:1-119](), [src/m5_unit_component/adapter_spi.cpp:1-106]()

## Class Architecture

The `AdapterSPI` system consists of three primary classes forming an inheritance hierarchy:

```mermaid
classDiagram
    class Adapter {
        <<abstract>>
        +Type type()
        +readWithTransaction(data, len)
        +writeWithTransaction(data, len, stop)
        +beginTransaction()
        +endTransaction()
        #Impl* _impl
    }
    
    class AdapterSPI {
        +AdapterSPI(SPIClass, SPISettings, cs)
        +uint8_t cs_pin()
        +beginTransaction()
        +endTransaction()
        +SPIImpl* impl()
    }
    
    class SPIImpl {
        <<nested in AdapterSPI>>
        +SPIImpl(cs)
        +uint8_t cs_pin()
        +SPIClass* getSPI()
        +beginTransaction()
        +endTransaction()
        #uint8_t _cs
    }
    
    class SPIClassImpl {
        <<nested in AdapterSPI>>
        +SPIClassImpl(spi, settings, cs)
        +SPIClass* getSPI()
        +beginTransaction()
        +endTransaction()
        +readWithTransaction(data, len)
        +writeWithTransaction(data, len, stop)
        +writeWithTransaction(reg8, data, len, stop)
        +writeWithTransaction(reg16, data, len, stop)
        -SPIClass* _spi
        -SPISettings _settings
        -static uint32_t transaction_count
    }
    
    Adapter <|-- AdapterSPI : inherits
    Adapter o-- "1" AdapterImpl : contains via unique_ptr
    AdapterImpl <|-- SPIImpl : nested class
    SPIImpl <|-- SPIClassImpl : nested class
    AdapterSPI ..> SPIImpl : uses
    AdapterSPI ..> SPIClassImpl : uses
```

**Class Hierarchy:**
| Class | Role | Key Members |
|-------|------|-------------|
| `Adapter` | Abstract base for all adapters | Type enum, transaction methods, Impl pointer |
| `AdapterSPI` | SPI-specific adapter interface | CS pin accessor, transaction forwarding |
| `SPIImpl` | Base SPI implementation | CS pin storage, virtual transaction hooks |
| `SPIClassImpl` | Arduino SPIClass backend | SPI bus pointer, settings, read/write implementation |

Sources: [src/m5_unit_component/adapter_spi.hpp:26-118](), [src/m5_unit_component/adapter_base.hpp]()

## Implementation Details

### SPIImpl Base Class

`SPIImpl` serves as the abstract base for all SPI backend implementations. It stores the chip select pin and defines the interface for transaction management.

**Key Members:**
- `_cs` (uint8_t): Chip select pin number (default 0xFF for invalid)
- `getSPI()`: Returns pointer to underlying `SPIClass` (nullptr in base)
- `beginTransaction()`: Virtual hook for starting SPI transaction
- `endTransaction()`: Virtual hook for ending SPI transaction

```mermaid
graph TB
    subgraph "SPIImpl Base Class"
        SPIImpl["SPIImpl<br/>━━━━━━━━<br/>_cs: uint8_t<br/>getSPI(): nullptr<br/>beginTransaction(): empty<br/>endTransaction(): empty"]
    end
    
    subgraph "Future Implementations"
        Future["M5HAL::SPIImpl<br/>━━━━━━━━<br/>_bus: hal::bus::Bus*<br/>Transaction via M5HAL"]
    end
    
    SPIImpl -.future.-> Future
    
    note1["Currently only SPIClassImpl exists<br/>M5HAL backend planned for future"]
    
    SPIImpl -.-> note1
```

Sources: [src/m5_unit_component/adapter_spi.hpp:28-53]()

### SPIClassImpl Arduino Backend

`SPIClassImpl` implements the SPI adapter using Arduino's `SPIClass`. It manages SPI transactions, CS pin control, and data transfer operations.

**Transaction Management:**
The implementation uses a static `transaction_count` to detect and prevent nested transactions, which are not supported.

**Read/Write Operations:**
- `readWithTransaction()`: Transfers dummy bytes and receives data via `transferBytes()`
- `writeWithTransaction(data, len)`: Sends raw data via `transferBytes()`
- `writeWithTransaction(reg8, data, len)`: Sends 8-bit register address followed by data
- `writeWithTransaction(reg16, data, len)`: Sends 16-bit register address (big-endian) followed by data

```mermaid
sequenceDiagram
    participant Component
    participant AdapterSPI
    participant SPIClassImpl
    participant SPIClass_HW as "SPIClass"
    participant GPIO
    
    Component->>AdapterSPI: beginTransaction()
    AdapterSPI->>SPIClassImpl: beginTransaction()
    
    alt transaction_count == 0
        SPIClassImpl->>SPIClassImpl: transaction_count++
        SPIClassImpl->>SPIClass_HW: beginTransaction(_settings)
        SPIClassImpl->>GPIO: digitalWrite(cs_pin, LOW)
        Note over SPIClassImpl: CS asserted
    else nested transaction
        SPIClassImpl->>SPIClassImpl: Log error "Don't nest!"
    end
    
    Component->>AdapterSPI: writeWithTransaction(reg, data, len)
    AdapterSPI->>SPIClassImpl: writeWithTransaction()
    SPIClassImpl->>SPIClass_HW: transferBytes(data, nullptr, len)
    
    Component->>AdapterSPI: endTransaction()
    AdapterSPI->>SPIClassImpl: endTransaction()
    
    alt transaction_count == 1
        SPIClassImpl->>GPIO: digitalWrite(cs_pin, HIGH)
        Note over SPIClassImpl: CS released
        SPIClassImpl->>SPIClass_HW: endTransaction()
        SPIClassImpl->>SPIClassImpl: transaction_count--
    else mismatched transaction
        SPIClassImpl->>SPIClassImpl: Log error "Don't nest!"
    end
```

Sources: [src/m5_unit_component/adapter_spi.cpp:22-101]()

## Constructor and Initialization

The `AdapterSPI` constructor creates an SPI adapter with Arduino backend:

```cpp
AdapterSPI::AdapterSPI(SPIClass& spi, const SPISettings& settings, const uint8_t cs)
    : Adapter(Adapter::Type::SPI, new AdapterSPI::SPIClassImpl(spi, settings, cs))
```

**Parameters:**
- `spi`: Reference to Arduino `SPIClass` instance (e.g., `SPI`)
- `settings`: SPI configuration (`SPISettings` with clock, bit order, mode)
- `cs`: Chip select pin number

The constructor:
1. Creates a new `SPIClassImpl` with the provided parameters
2. Passes it to the `Adapter` base constructor with type `Adapter::Type::SPI`
3. Stores the implementation via `unique_ptr` in `_impl`

Sources: [src/m5_unit_component/adapter_spi.cpp:97-101]()

## Usage Patterns

### Basic SPI Unit Integration

This example demonstrates typical SPI unit usage with `UnitUnified` manager:

```mermaid
graph LR
    subgraph "Application Setup"
        A1["M5.begin()"]
        A2["Get SPI pins<br/>sd_spi_sclk/mosi/miso"]
        A3["SPI.begin(sclk, miso, mosi)"]
        A4["Create SPISettings<br/>clock, bit order, mode"]
        A5["Units.add(unit, SPI, settings)"]
        A6["Units.begin()"]
    end
    
    subgraph "Component Initialization"
        C1["AdapterSPI constructor"]
        C2["SPIClassImpl created"]
        C3["Store SPI*, settings, cs_pin"]
    end
    
    subgraph "Loop Execution"
        L1["Units.update()"]
        L2["unit.update()"]
        L3["beginTransaction()"]
        L4["SPI operations"]
        L5["endTransaction()"]
    end
    
    A1 --> A2 --> A3 --> A4 --> A5
    A5 --> C1 --> C2 --> C3
    A5 --> A6
    A6 --> L1 --> L2 --> L3 --> L4 --> L5
```

**Example Code Pattern (from README):**
```cpp
// Initialize SPI bus
auto spi_sclk = M5.getPin(m5::pin_name_t::sd_spi_sclk);
auto spi_mosi = M5.getPin(m5::pin_name_t::sd_spi_mosi);
auto spi_miso = M5.getPin(m5::pin_name_t::sd_spi_miso);
SPI.begin(spi_sclk, spi_miso, spi_mosi);

// Create settings and add unit
SPISettings settings = {10000000, MSBFIRST, SPI_MODE1};
Units.add(unit, SPI, settings);
Units.begin();
```

Sources: [README.md:175-214](), [README.ja.md:175-214]()

### Transaction Pattern

Components interact with `AdapterSPI` through the standard adapter transaction pattern:

```mermaid
stateDiagram-v2
    [*] --> Idle
    
    Idle --> TransactionActive : beginTransaction()
    note right of TransactionActive
        transaction_count = 1
        CS pin = LOW
        SPI.beginTransaction()
    end note
    
    TransactionActive --> Writing : writeWithTransaction()
    TransactionActive --> Reading : readWithTransaction()
    
    Writing --> TransactionActive : transferBytes()
    Reading --> TransactionActive : transferBytes()
    
    TransactionActive --> Idle : endTransaction()
    note right of Idle
        CS pin = HIGH
        SPI.endTransaction()
        transaction_count = 0
    end note
    
    TransactionActive --> Error : nested beginTransaction()
    Error --> Error : Log "Don't nest!"
```

**Transaction Safety:**
- `transaction_count` static variable prevents nesting
- Attempting nested transactions logs error: "Don't nest!"
- CS pin controlled automatically with transaction lifecycle
- No manual CS pin manipulation required by components

Sources: [src/m5_unit_component/adapter_spi.cpp:27-47]()

## Register Addressing

`AdapterSPI` supports both 8-bit and 16-bit register addressing for different unit protocols:

### 8-bit Register Write

```mermaid
graph LR
    A["writeWithTransaction(reg8, data, len)"]
    B["Write register byte"]
    C["Write data bytes"]
    D["Return OK/ERROR"]
    
    A --> B --> C --> D
    
    note1["Example: reg=0x42<br/>data=[0x01, 0x02]<br/>Transfers: 0x42 0x01 0x02"]
    C -.-> note1
```

**Implementation:**
```cpp
// From adapter_spi.cpp:76-84
m5::hal::error::error_t writeWithTransaction(const uint8_t reg, 
                                            const uint8_t* data,
                                            const size_t len, 
                                            const uint32_t)
{
    auto ret = writeWithTransaction(&reg, 1, 0);
    if (data && len && ret == m5::hal::error::error_t::OK) {
        ret = writeWithTransaction(data, len, 0);
    }
    return ret;
}
```

### 16-bit Register Write

```mermaid
graph LR
    A["writeWithTransaction(reg16, data, len)"]
    B["Convert to big-endian<br/>big_uint16_t"]
    C["Write 2 register bytes"]
    D["Write data bytes"]
    E["Return OK/ERROR"]
    
    A --> B --> C --> D --> E
    
    note1["Example: reg=0x1234<br/>data=[0xAB]<br/>Transfers: 0x12 0x34 0xAB<br/>Big-endian byte order"]
    D -.-> note1
```

**Implementation:**
```cpp
// From adapter_spi.cpp:86-95
m5::hal::error::error_t writeWithTransaction(const uint16_t reg,
                                            const uint8_t* data,
                                            const size_t len,
                                            const uint32_t)
{
    m5::types::big_uint16_t r(reg);  // Convert to big-endian
    auto ret = writeWithTransaction(r.data(), r.size(), 0);
    if (data && len && ret == m5::hal::error::error_t::OK) {
        ret = writeWithTransaction(data, len, 0);
    }
    return ret;
}
```

Sources: [src/m5_unit_component/adapter_spi.cpp:76-95]()

## Data Transfer Operations

### Read Operation

Reading from SPI devices involves sending dummy bytes and receiving data:

```mermaid
graph TB
    subgraph "readWithTransaction Flow"
        R1["readWithTransaction(buffer, len)"]
        R2["_spi->transferBytes(nullptr, buffer, len)"]
        R3["Return hal::error::error_t::OK"]
    end
    
    R1 --> R2 --> R3
    
    note1["Sends dummy bytes (0x00)<br/>Receives len bytes into buffer<br/>CS controlled by transaction<br/>brackets"]
    
    R2 -.-> note1
```

**Implementation Note:**
The code includes commented-out alternative implementation that uses `transfer()` in a loop. The active implementation uses `transferBytes()` for better performance.

Sources: [src/m5_unit_component/adapter_spi.cpp:49-60]()

### Write Operation

Writing to SPI devices transfers data bytes directly:

```mermaid
graph TB
    subgraph "writeWithTransaction Flow"
        W1["writeWithTransaction(data, len)"]
        W2["_spi->transferBytes(data, nullptr, len)"]
        W3["Return hal::error::error_t::OK"]
    end
    
    W1 --> W2 --> W3
    
    note1["Sends len bytes from data<br/>Discards received bytes<br/>CS controlled by transaction<br/>brackets"]
    
    W2 -.-> note1
```

**Performance:**
The implementation uses `SPIClass::transferBytes()` for bulk operations rather than looping with `transfer()` calls. This provides better performance by allowing the underlying SPI hardware to handle the transfer efficiently.

Sources: [src/m5_unit_component/adapter_spi.cpp:62-74]()

## Chip Select (CS) Pin Management

The CS pin is automatically managed during SPI transactions:

```mermaid
graph TB
    subgraph "CS Pin Control Flow"
        CS1["beginTransaction()"]
        CS2{"transaction_count == 0?"}
        CS3["digitalWrite(cs_pin, LOW)"]
        CS4["CS asserted (LOW)"]
        CS5["SPI operations..."]
        CS6["endTransaction()"]
        CS7{"transaction_count == 1?"}
        CS8["digitalWrite(cs_pin, HIGH)"]
        CS9["CS released (HIGH)"]
    end
    
    CS1 --> CS2
    CS2 -->|Yes| CS3 --> CS4
    CS2 -->|No| CS5
    CS4 --> CS5
    CS5 --> CS6 --> CS7
    CS7 -->|Yes| CS8 --> CS9
    CS7 -->|No| CS9
```

**CS Pin Lifecycle:**
| Transaction Event | CS Pin State | transaction_count |
|-------------------|--------------|-------------------|
| Before beginTransaction() | HIGH (idle) | 0 |
| After beginTransaction() | LOW (active) | 1 |
| During operations | LOW (active) | 1 |
| After endTransaction() | HIGH (idle) | 0 |
| Nested calls (error) | Unchanged | Error logged |

**Storage:**
The CS pin number is stored in `SPIImpl::_cs` (default 0xFF for invalid). It's set during `SPIClassImpl` construction and accessed via `cs_pin()` accessor.

Sources: [src/m5_unit_component/adapter_spi.cpp:27-47](), [src/m5_unit_component/adapter_spi.hpp:30-52]()

## Integration with Component System

`AdapterSPI` integrates with the component system following the same pattern as other adapters:

```mermaid
graph TB
    subgraph "Component Layer"
        Comp["Component<br/>━━━━━━━━<br/>shared_ptr<Adapter> _adapter"]
        Unit["Concrete Unit<br/>e.g. UnitFoo"]
    end
    
    subgraph "Adapter Layer"
        AdapterSPI["AdapterSPI<br/>━━━━━━━━<br/>Type::SPI<br/>unique_ptr<Impl> _impl"]
        SPIClassImpl["SPIClassImpl<br/>━━━━━━━━<br/>SPIClass* _spi<br/>SPISettings _settings<br/>uint8_t _cs"]
    end
    
    subgraph "Hardware Layer"
        SPIClass["SPIClass (Arduino)<br/>━━━━━━━━<br/>beginTransaction()<br/>endTransaction()<br/>transferBytes()"]
        GPIO["GPIO Hardware<br/>━━━━━━━━<br/>CS pin control"]
    end
    
    subgraph "UnitUnified Manager"
        Manager["UnitUnified::add()<br/>━━━━━━━━<br/>create AdapterSPI<br/>assign to component<br/>via shared_ptr"]
    end
    
    Unit -.inherits.-> Comp
    Comp -->|owns| AdapterSPI
    AdapterSPI -->|contains| SPIClassImpl
    SPIClassImpl -->|uses| SPIClass
    SPIClassImpl -->|controls| GPIO
    Manager -.creates.-> AdapterSPI
    Manager -.assigns.-> Comp
```

**Integration Points:**
1. `UnitUnified::add(Component&, SPIClass&, SPISettings)` creates `AdapterSPI`
2. Adapter stored in `Component::_adapter` as `shared_ptr<Adapter>`
3. Component calls transaction methods during `update()`
4. Multiple components can theoretically share adapter (unusual for SPI)
5. CS pin prevents simultaneous access from multiple components

Sources: [src/m5_unit_component/adapter_spi.hpp:26-118](), [README.md:175-214]()

## Comparison with Other Adapters

`AdapterSPI` follows the same architectural pattern as other communication adapters:

| Adapter | Backend Classes | Hardware Abstraction | Key Differences |
|---------|----------------|---------------------|-----------------|
| `AdapterI2C` | `WireImpl`, `BusImpl` | TwoWire, M5HAL::Bus | Address-based, shared bus, no CS pin |
| `AdapterGPIO` | `GPIOImplV1`, `GPIOImplV2` | RMT v1/v2 | Pulse timing, RMT channels, version detection |
| `AdapterUART` | `UARTImpl` | HardwareSerial | Serial stream, baud config, no transactions |
| `AdapterSPI` | `SPIClassImpl` | SPIClass | CS pin control, transaction nesting check, settings |

**Common Patterns:**
- Pimpl idiom with nested `Impl` classes
- Virtual methods in base for polymorphism
- `readWithTransaction()` / `writeWithTransaction()` interface
- Support for multiple backends (current Arduino, future M5HAL)
- Transaction bracketing for bus safety

**SPI-Specific Features:**
- CS pin management integrated with transactions
- Static `transaction_count` for nesting detection
- `SPISettings` configuration (clock, bit order, mode)
- 8-bit and 16-bit register addressing support

Sources: [src/m5_unit_component/adapter_spi.hpp:1-119](), [src/m5_unit_component/adapter_i2c.hpp:1-247]()

## Future M5HAL Integration

The adapter is designed to support M5HAL backend in the future:

```mermaid
graph TB
    subgraph "Current Implementation"
        Current["AdapterSPI<br/>━━━━━━━━<br/>SPIClassImpl only<br/>Arduino backend"]
    end
    
    subgraph "Future Implementation"
        Future["AdapterSPI<br/>━━━━━━━━<br/>SPIClassImpl: Arduino<br/>M5HALSPIImpl: M5HAL"]
        SPIClassImpl["SPIClassImpl<br/>━━━━━━━━<br/>_spi: SPIClass*"]
        M5HALImpl["M5HALSPIImpl<br/>━━━━━━━━<br/>_bus: hal::bus::Bus*"]
    end
    
    subgraph "Backend Selection"
        Select["Constructor overloading<br/>━━━━━━━━<br/>AdapterSPI(SPIClass&)<br/>AdapterSPI(hal::bus::Bus*)"]
    end
    
    Current -.planned evolution.-> Future
    Future --> SPIClassImpl
    Future --> M5HALImpl
    Future --> Select
    
    note1["Similar to AdapterI2C pattern:<br/>- WireImpl for Arduino Wire<br/>- BusImpl for M5HAL Bus<br/>Both implementing same interface"]
    
    Future -.-> note1
```

**Planned Changes:**
- New `M5HALSPIImpl` class implementing `SPIImpl` interface
- Constructor overload: `AdapterSPI(m5::hal::bus::Bus*)`
- M5HAL transaction API integration
- Unified error handling via `m5::hal::error::error_t`

**Design Note:**
The comment in the header states: "Currently handles SPI directly, but will handle via M5HAL in the future" [adapter_spi.hpp:9](), indicating this is a planned enhancement.

Sources: [src/m5_unit_component/adapter_spi.hpp:8-10](), [src/m5_unit_component/adapter_i2c.hpp:139-171]()

## Error Handling

`AdapterSPI` uses M5HAL error types for consistent error reporting:

**Error Type:**
```cpp
m5::hal::error::error_t
```

**Possible Return Values:**
| Error Code | Meaning | When Returned |
|------------|---------|---------------|
| `OK` | Operation successful | Normal completion |
| `UNKNOWN_ERROR` | Unspecified failure | Should not occur in current implementation |

**Transaction Nesting Errors:**
Rather than returning error codes, nested transaction attempts log errors via `M5_LIB_LOGE()`:
- "Don't nest!" logged if `beginTransaction()` called when `transaction_count > 0`
- "Don't nest!" logged if `endTransaction()` called when `transaction_count != 1`

**Error Logging:**
```cpp
// From adapter_spi.cpp:34-35
M5_LIB_LOGE("Don't nest!");
```

This approach prioritizes debugging information over error propagation for transaction management issues.

Sources: [src/m5_unit_component/adapter_spi.cpp:27-47]()

## Platform Support

`AdapterSPI` is conditionally compiled for Arduino platform:

```mermaid
graph TB
    subgraph "Compilation Control"
        Define["#if defined(ARDUINO)"]
        SPIClassDef["SPIClassImpl definition"]
        Constructor["AdapterSPI constructor"]
        EndIf["#endif"]
    end
    
    Define --> SPIClassDef
    SPIClassDef --> Constructor
    Constructor --> EndIf
    
    note1["All Arduino-specific code<br/>wrapped in ARDUINO macro<br/>Prepares for future ESP-IDF<br/>support via M5HAL"]
    
    Define -.-> note1
```

**Platform Dependencies:**
- `#if defined(ARDUINO)` wraps all Arduino-specific code
- Requires `<SPI.h>` Arduino header
- Uses Arduino `digitalWrite()` for CS pin control
- Depends on Arduino `SPIClass` and `SPISettings`

**Supported Platforms:**
- ESP32 with Arduino framework (all M5Stack devices)
- Future: ESP-IDF via M5HAL (not yet implemented)

Sources: [src/m5_unit_component/adapter_spi.hpp:15-17](), [src/m5_unit_component/adapter_spi.cpp:19](), [platformio.ini:18-28]()
