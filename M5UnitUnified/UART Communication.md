M5UnitUnified UART Communication

# UART Communication

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [platformio.ini](platformio.ini)
- [src/googletest/test_helper.hpp](src/googletest/test_helper.hpp)
- [src/googletest/test_template.hpp](src/googletest/test_template.hpp)
- [src/m5_unit_component/adapter.cpp](src/m5_unit_component/adapter.cpp)
- [src/m5_unit_component/adapter_uart.cpp](src/m5_unit_component/adapter_uart.cpp)
- [src/m5_unit_component/pin.cpp](src/m5_unit_component/pin.cpp)
- [src/m5_unit_component/pin.hpp](src/m5_unit_component/pin.hpp)

</details>



## Purpose and Scope

This document describes the UART communication abstraction in M5UnitUnified, specifically how `AdapterUART` enables components to communicate with M5Stack units that use serial interfaces. The adapter wraps Arduino's `HardwareSerial` class to provide a unified interface consistent with other communication protocols.

For I2C communication, see [I2C Communication](#4.1). For GPIO/RMT-based communication, see [GPIO and RMT](#4.2). For SPI communication, see [SPI Communication](#4.4). For general adapter architecture concepts, see [Adapter Pattern](#3.3).

---

## Architecture Overview

`AdapterUART` is one of four concrete adapter implementations in M5UnitUnified, providing serial communication capabilities through Arduino's `HardwareSerial` API. The adapter uses the Pimpl (Pointer to Implementation) pattern to isolate hardware-specific details.

### Adapter Hierarchy

```mermaid
classDiagram
    class Adapter {
        <<abstract>>
        +Type type()
        +flush()
        +flushRX()
        +setTimeout(uint32_t ms)
        #UARTImpl* _impl
    }
    
    class AdapterUART {
        +AdapterUART(HardwareSerial&)
        +flush()
        +flushRX()
        +setTimeout(uint32_t ms)
    }
    
    class UARTImpl {
        <<interface>>
        +readWithTransaction(uint8_t*, size_t)
        +writeWithTransaction(uint8_t*, size_t, uint32_t)
        +flush()
        +flushRX()
        +setTimeout(uint32_t)
    }
    
    class SerialImpl {
        -HardwareSerial* _serial
        +SerialImpl(HardwareSerial&)
        +readWithTransaction(uint8_t*, size_t)
        +writeWithTransaction(uint8_t*, size_t, uint32_t)
        +flush()
        +flushRX()
        +setTimeout(uint32_t)
    }
    
    class HardwareSerial {
        <<Arduino>>
        +begin(baud, config, rx, tx)
        +end()
        +readBytes(uint8_t*, size_t)
        +write(uint8_t*, size_t)
        +available()
        +flush()
        +setTimeout(uint32_t)
    }
    
    Adapter <|-- AdapterUART
    AdapterUART *-- UARTImpl
    UARTImpl <|.. SerialImpl
    SerialImpl --> HardwareSerial
```

**Sources:** [src/m5_unit_component/adapter_uart.cpp:1-66](), [README.md:125-173]()

---

## SerialImpl Implementation

The `SerialImpl` class wraps Arduino's `HardwareSerial` to implement the `UARTImpl` interface. This implementation currently provides the only UART backend, though future M5HAL support is planned.

### Core Transaction Methods

| Method | Purpose | Return Type |
|--------|---------|-------------|
| `readWithTransaction()` | Read `len` bytes into buffer | `m5::hal::error::error_t` |
| `writeWithTransaction()` | Write `len` bytes from buffer | `m5::hal::error::error_t` |
| `flush()` | Wait for TX buffer to empty | `void` |
| `flushRX()` | Discard all RX buffer data | `void` |
| `setTimeout()` | Set read timeout in milliseconds | `void` |

**Sources:** [src/m5_unit_component/adapter_uart.cpp:25-62]()

### Read/Write Implementation Details

```mermaid
sequenceDiagram
    participant Component
    participant SerialImpl
    participant HardwareSerial
    
    Note over Component,HardwareSerial: Write Transaction
    Component->>SerialImpl: writeWithTransaction(data, len)
    SerialImpl->>HardwareSerial: write(data, len)
    HardwareSerial-->>SerialImpl: bytes_written
    alt bytes_written == len
        SerialImpl-->>Component: error_t::OK
    else
        SerialImpl-->>Component: error_t::TIMEOUT_ERROR
    end
    
    Note over Component,HardwareSerial: Read Transaction
    Component->>SerialImpl: readWithTransaction(buffer, len)
    SerialImpl->>HardwareSerial: readBytes(buffer, len)
    HardwareSerial-->>SerialImpl: bytes_read
    alt bytes_read == len
        SerialImpl-->>Component: error_t::OK
    else
        SerialImpl-->>Component: error_t::TIMEOUT_ERROR
    end
```

The implementation uses exact-length matching: transactions return `TIMEOUT_ERROR` if the number of bytes read or written does not match the requested length. The timeout value set by `setTimeout()` applies to the underlying `HardwareSerial::readBytes()` method.

**Sources:** [src/m5_unit_component/adapter_uart.cpp:46-56]()

---

## UART Buffer Management

### Flush Operations

`AdapterUART` provides two distinct flush operations:

| Operation | Implementation | Use Case |
|-----------|---------------|----------|
| `flush()` | `_serial->flush()` | Ensure TX data is transmitted before proceeding |
| `flushRX()` | Read and discard all available bytes | Clear stale RX data before command |

The `flushRX()` method iteratively calls `_serial->read()` while `_serial->available()` returns true, ensuring the receive buffer is completely emptied.

**Sources:** [src/m5_unit_component/adapter_uart.cpp:29-39]()

---

## Usage Pattern

### Standard Integration with UnitUnified Manager

```mermaid
flowchart TD
    Start["Application setup()"]
    M5Begin["M5.begin()"]
    GetPins["M5.getPin() for RX/TX"]
    CheckPort{"Port available?"}
    FallbackPins["Use alternate pins"]
    SelectSerial["Select Serial1/Serial2"]
    SerialEnd["serial.end()"]
    SerialBegin["serial.begin(baud, config, rx, tx)"]
    CreateUnit["new UnitFinger()"]
    UnitsAdd["Units.add(unit, serial)"]
    UnitsBegin["Units.begin()"]
    CheckSuccess{"Success?"}
    Ready["Ready for operation"]
    Failed["Initialization failed"]
    
    Start --> M5Begin
    M5Begin --> GetPins
    GetPins --> CheckPort
    CheckPort -->|Yes| SelectSerial
    CheckPort -->|No| FallbackPins
    FallbackPins --> SelectSerial
    SelectSerial --> SerialEnd
    SerialEnd --> SerialBegin
    SerialBegin --> CreateUnit
    CreateUnit --> UnitsAdd
    UnitsAdd --> UnitsBegin
    UnitsBegin --> CheckSuccess
    CheckSuccess -->|true| Ready
    CheckSuccess -->|false| Failed
```

**Configuration Requirements:**

1. **Pin Selection**: Use `M5.getPin()` to retrieve RX/TX pin numbers for the target port
2. **Serial Instance**: Select appropriate `HardwareSerial` based on `SOC_UART_NUM`
3. **Baud Rate**: Configure according to unit specifications (e.g., 19200 for UnitFinger)
4. **Serial Format**: Specify data bits, parity, stop bits (e.g., `SERIAL_8N1`)

**Sources:** [README.md:125-173](), [README.ja.md:125-173]()

### Example: UnitFinger Initialization

The following pattern from README demonstrates complete UART unit setup:

```cpp
// Pin retrieval with fallback
auto pin_num_in  = M5.getPin(m5::pin_name_t::port_c_rxd);
auto pin_num_out = M5.getPin(m5::pin_name_t::port_c_txd);
if (pin_num_in < 0 || pin_num_out < 0) {
    Wire.end();  // Release I2C pins
    pin_num_in  = M5.getPin(m5::pin_name_t::port_a_pin1);
    pin_num_out = M5.getPin(m5::pin_name_t::port_a_pin2);
}

// Serial instance selection
#if SOC_UART_NUM > 2
    auto& s = Serial2;
#elif SOC_UART_NUM > 1
    auto& s = Serial1;
#endif

// Configuration and registration
s.end();
s.begin(19200, SERIAL_8N1, pin_num_in, pin_num_out);
Units.add(unit, s);
Units.begin();
```

The `AdapterUART` constructor is invoked internally by `Units.add(unit, s)`, wrapping the `HardwareSerial` reference in a `SerialImpl` instance.

**Sources:** [README.md:140-164]()

---

## Component-Only Pattern

For applications not using `UnitUnified` manager, components can be assigned UART adapters directly:

```mermaid
flowchart LR
    Component["unit::Component"]
    AdapterUART["AdapterUART"]
    SerialImpl["SerialImpl"]
    HardwareSerial["HardwareSerial"]
    
    Component -->|"assign(serial)"| AdapterUART
    AdapterUART -->|"owns via _impl"| SerialImpl
    SerialImpl -->|"references"| HardwareSerial
    
    Note1["unit.assign(serial) creates\nAdapterUART with SerialImpl"]
    Note1 -.-> AdapterUART
```

The `Component::assign(HardwareSerial&)` method constructs an `AdapterUART` with internal `SerialImpl`, storing it as a `shared_ptr<Adapter>` for lifetime management.

**Sources:** [README.md:216-218]()

---

## Testing Infrastructure

### UARTComponentTestBase Template

The test framework provides `UARTComponentTestBase<U, TP>` for UART component validation:

```mermaid
classDiagram
    class TestWithParam~TP~ {
        <<GoogleTest>>
    }
    
    class UARTComponentTestBase~U,TP~ {
        #SetUp()
        #TearDown()
        #begin() bool
        #is_using_hal() bool*
        #get_instance() U**
        #init_serial() HardwareSerial**
        #unit unique_ptr~U~
        #Units UnitUnified
        #serial HardwareSerial*
        #ustr string
    }
    
    TestWithParam~TP~ <|-- UARTComponentTestBase~U,TP~
    
    note for UARTComponentTestBase~U,TP~ "* Pure virtual method\n** Pure virtual method\nSubclasses implement to return\nspecific unit instances and\nserial configurations"
```

### Test Lifecycle

| Phase | Method | Purpose |
|-------|--------|---------|
| Setup | `SetUp()` | Call `get_instance()`, `init_serial()`, verify `begin()` |
| Execution | Test methods | Exercise unit functionality |
| Teardown | `TearDown()` | Cleanup resources |

### Serial Initialization Pattern

The `begin()` method demonstrates the test initialization sequence:

1. **HAL Check**: `is_using_hal()` determines backend (currently always false for UART)
2. **Serial Init**: `init_serial()` returns configured `HardwareSerial*`
3. **Registration**: `Units.add(*unit, *serial)` creates `AdapterUART`
4. **Begin**: `Units.begin()` initializes component

**Sources:** [src/googletest/test_template.hpp:173-226]()

---

## Future M5HAL Integration

The current implementation uses Arduino's `HardwareSerial` directly, but the architecture supports future M5HAL integration:

### Planned UARTImpl Variants

```mermaid
graph TB
    UARTImpl["UARTImpl Interface"]
    
    SerialImpl["SerialImpl<br/>(Current)"]
    HALImpl["HAL UARTImpl<br/>(Planned)"]
    
    HardwareSerial["Arduino HardwareSerial"]
    M5HAL["m5::hal::uart::*"]
    
    UARTImpl --> SerialImpl
    UARTImpl --> HALImpl
    
    SerialImpl --> HardwareSerial
    HALImpl --> M5HAL
    
    Note1["Compile-time selection<br/>based on framework"]
    Note1 -.-> UARTImpl
```

The adapter's use of `m5::hal::error::error_t` return types and interface-based design facilitates this migration path. Comments in the source indicate this intention: "Currently handles Serial directly, but will handle via M5HAL in the future."

**Sources:** [src/m5_unit_component/adapter_uart.cpp:8-9](), [src/googletest/test_template.hpp:205-208]()

---

## Transaction Error Handling

All `AdapterUART` transactions return `m5::hal::error::error_t`:

| Error Code | Condition | Typical Cause |
|------------|-----------|---------------|
| `error_t::OK` | Transaction completed successfully | All bytes read/written |
| `error_t::TIMEOUT_ERROR` | Transaction failed | Incomplete read/write within timeout |

Components should check return values and handle errors appropriately:

```cpp
auto err = adapter->readWithTransaction(buffer, expected_length);
if (err != m5::hal::error::error_t::OK) {
    // Handle timeout or communication failure
}
```

The timeout value is configurable via `setTimeout(ms)` and applies to both read and write operations through the underlying `HardwareSerial` implementation.

**Sources:** [src/m5_unit_component/adapter_uart.cpp:46-56]()

---

## Supported Frameworks and Limitations

### Current Support

- **Framework**: Arduino only (conditional compilation via `#if defined(ARDUINO)`)
- **Backend**: `HardwareSerial` class (Serial, Serial1, Serial2, etc.)
- **Platforms**: ESP32 variants with multiple UART peripherals

### Platform-Specific Considerations

The number of available `HardwareSerial` instances varies by ESP32 variant:
- ESP32: 3 UARTs (Serial, Serial1, Serial2)
- ESP32-S2/S3: 2 UARTs (Serial, Serial1)
- ESP32-C3/C6: 2 UARTs (Serial, Serial1)

Applications must conditionally select appropriate instances based on `SOC_UART_NUM` as shown in the README examples.

**Sources:** [src/m5_unit_component/adapter_uart.cpp:12-15](), [README.md:150-156](), [platformio.ini:1-354]()
