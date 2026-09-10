M5UnitUnified Test Framework

# Test Framework

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [src/googletest/test_helper.hpp](src/googletest/test_helper.hpp)
- [src/googletest/test_template.hpp](src/googletest/test_template.hpp)
- [src/m5_unit_component/adapter_uart.cpp](src/m5_unit_component/adapter_uart.cpp)

</details>



## Purpose and Scope

This document describes the GoogleTest-based testing infrastructure provided by M5UnitUnified for validating component implementations. The framework includes environment setup fixtures, parameterized test base classes for different communication protocols (I2C, GPIO, UART), and helper functions for common validation patterns like periodic measurement testing.

For guidance on writing actual tests using this framework, see [Writing Unit Tests](#7.2). For information about component validation patterns, see [Component Validation Tests](#7.3).

**Sources:** [src/googletest/test_template.hpp:1-231](), [src/googletest/test_helper.hpp:1-89]()

---

## GoogleTest Integration

M5UnitUnified integrates with the GoogleTest framework to provide structured testing capabilities for component implementations. The test infrastructure resides in the `m5::unit::googletest` namespace and provides both environmental fixtures and base classes for parameterized testing.

The framework is organized into two primary files:
- **test_template.hpp**: Defines `GlobalFixture` and test base classes (`ComponentTestBase`, `GPIOComponentTestBase`, `UARTComponentTestBase`)
- **test_helper.hpp**: Provides utility functions for common test patterns, particularly periodic measurement validation

All test classes are designed as templates to support parameterized testing via GoogleTest's `INSTANTIATE_TEST_SUITE_P` macro pattern.

**Sources:** [src/googletest/test_template.hpp:19-25](), [src/googletest/test_helper.hpp:18-20]()

---

## GlobalFixture Class

### Overview

The `GlobalFixture` class configures the overall test environment by initializing the TwoWire (I2C) interface with specific frequency and bus number settings. It extends `::testing::Environment` to integrate with GoogleTest's global setup mechanism.

```mermaid
classDiagram
    class testing_Environment["::testing::Environment"] {
        <<GoogleTest>>
        +SetUp() virtual
        +TearDown() virtual
    }
    
    class GlobalFixture["GlobalFixture&lt;FREQ, WNUM&gt;"] {
        +SetUp() override
        -static_assert WNUM &lt; 2
    }
    
    testing_Environment <|-- GlobalFixture
    
    note for GlobalFixture "Template Parameters:\nFREQ: TwoWire frequency (Hz)\nWNUM: Wire number (0 or 1)"
```

**Diagram: GlobalFixture Class Structure**

### Template Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `FREQ` | `uint32_t` | (required) | TwoWire operating frequency in Hz (e.g., 400000 for 400kHz) |
| `WNUM` | `uint32_t` | `0` | Wire instance number (0 for `Wire`, 1 for `Wire1`). Limited to values less than 2. |

**Sources:** [src/googletest/test_template.hpp:28-35]()

### SetUp Behavior

The `SetUp()` method performs the following initialization sequence:

1. Retrieves SDA and SCL pin numbers from M5Unified configuration using `M5.getPin()`
2. Selects the appropriate TwoWire instance based on `WNUM` template parameter
3. Checks if the Wire interface is already initialized using `i2cIsInit(WNUM)`
4. If already initialized, terminates the existing Wire instance and logs a warning
5. Begins the Wire interface with configured pins and frequency

Special handling exists for ESP32-C6 targets, which support only a single Wire instance.

**Sources:** [src/googletest/test_template.hpp:38-53]()

---

## Test Base Classes

The test framework provides three specialized base classes for testing components using different communication protocols. Each base class follows a similar pattern but adapts to the specific requirements of its protocol.

```mermaid
graph TB
    subgraph "GoogleTest Base"
        TestWithParam["::testing::TestWithParam&lt;TP&gt;"]
    end
    
    subgraph "M5UnitUnified Test Bases"
        ComponentTestBase["ComponentTestBase&lt;U, TP&gt;"]
        GPIOComponentTestBase["GPIOComponentTestBase&lt;U, TP&gt;"]
        UARTComponentTestBase["UARTComponentTestBase&lt;U, TP&gt;"]
    end
    
    subgraph "Protocol Support"
        I2C["I2C Communication\n- TwoWire (Arduino)\n- m5::hal::bus::Bus (M5HAL)"]
        GPIO_RMT["GPIO/RMT\n- Direct GPIO pins\n- RMT driver"]
        UART_Serial["UART\n- HardwareSerial\n- Future M5HAL support"]
    end
    
    TestWithParam --> ComponentTestBase
    TestWithParam --> GPIOComponentTestBase
    TestWithParam --> UARTComponentTestBase
    
    ComponentTestBase -.uses.-> I2C
    GPIOComponentTestBase -.uses.-> GPIO_RMT
    UARTComponentTestBase -.uses.-> UART_Serial
    
    note1["Common Pattern:\n- SetUp() / TearDown()\n- begin() implementation\n- Pure virtual: is_using_hal()\n- Pure virtual: get_instance()\n- Members: unit, Units, ustr"]
    
    ComponentTestBase -.implements.-> note1
    GPIOComponentTestBase -.implements.-> note1
    UARTComponentTestBase -.implements.-> note1
```

**Diagram: Test Base Class Hierarchy and Protocol Mapping**

### Common Pattern

All three test base classes share a common structure:

| Element | Type | Purpose |
|---------|------|---------|
| Template Parameter `U` | Component-derived class | The unit type being tested (validated via `std::is_base_of`) |
| Template Parameter `TP` | Test parameter type | Parameter type for `INSTANTIATE_TEST_SUITE_P` |
| `SetUp()` | override method | Instantiates unit, validates initialization, calls `begin()` |
| `TearDown()` | override method | Cleanup (currently empty, can be overridden) |
| `begin()` | virtual method | Protocol-specific initialization logic |
| `is_using_hal()` | pure virtual | Returns `true` if test should use M5HAL backend |
| `get_instance()` | pure virtual | Factory method returning `U*` instance |
| `unit` | `std::unique_ptr<U>` | Managed pointer to component instance |
| `Units` | `m5::unit::UnitUnified` | Manager instance for component registration |
| `ustr` | `std::string` | Formatted string with unit name and backend type |

**Sources:** [src/googletest/test_template.hpp:62-110](), [src/googletest/test_template.hpp:119-171](), [src/googletest/test_template.hpp:180-226]()

---

## ComponentTestBase (I2C)

### Overview

`ComponentTestBase` is designed for testing I2C-based components. It supports dual backend implementation: Arduino's TwoWire library and M5HAL's Bus abstraction.

### SetUp Lifecycle

```mermaid
sequenceDiagram
    participant Test as "Test Instance"
    participant SetUp as "SetUp()"
    participant Factory as "get_instance()"
    participant Begin as "begin()"
    participant Units as "UnitUnified"
    
    Test->>SetUp: Called by GoogleTest
    SetUp->>Factory: unit.reset(get_instance())
    Factory-->>SetUp: U* instance
    
    alt unit is nullptr
        SetUp->>Test: FAIL() + GTEST_SKIP()
    end
    
    SetUp->>SetUp: Format ustr with deviceName()
    SetUp->>Begin: begin()
    
    alt is_using_hal() == true
        Begin->>Units: add(*unit, i2c_bus)
    else TwoWire
        Begin->>Units: add(*unit, Wire)
    end
    
    Begin->>Units: Units.begin()
    Units-->>Begin: success/failure
    
    alt begin() failed
        Begin-->>SetUp: return false
        SetUp->>Test: FAIL() + GTEST_SKIP()
    end
    
    SetUp-->>Test: Ready for test
```

**Diagram: ComponentTestBase SetUp Sequence**

### Backend Selection

The `begin()` method implements backend selection logic:

**Using M5HAL Path** (when `is_using_hal()` returns `true`):
1. Retrieves SDA/SCL pins from M5Unified
2. Constructs `m5::hal::bus::I2CBusConfig` with GPIO pin objects
3. Obtains I2C bus via `m5::hal::bus::i2c::getBus()`
4. Registers unit with `Units.add(*unit, i2c_bus)`

**Using TwoWire Path** (when `is_using_hal()` returns `false`):
1. Directly registers unit with `Units.add(*unit, Wire)`

Both paths conclude with `Units.begin()` to initialize the component.

**Sources:** [src/googletest/test_template.hpp:57-110]()

---

## GPIOComponentTestBase

### Overview

`GPIOComponentTestBase` is designed for testing GPIO-based components that use the RMT driver for pulse generation and measurement. It includes fallback logic for boards with different port configurations.

### Pin Selection Strategy

The `begin()` method implements a two-tier pin selection strategy:

```mermaid
flowchart TD
    Start["begin() called"]
    
    GetPortB["Get Port B pins:\nport_b_in, port_b_out"]
    CheckPortB{"Port B pins\navailable?"}
    
    UsePortB["Use Port B pins"]
    
    WireEnd["Wire.end()\nFree Port A for GPIO"]
    GetPortA["Get Port A pins:\nport_a_pin1, port_a_pin2"]
    UsePortA["Use Port A pins"]
    
    CheckHAL{"is_using_hal()?"}
    ReturnFalse["return false\n(HAL not yet implemented)"]
    
    AddGPIO["Units.add(*unit,\npin_in, pin_out)"]
    UnitsBegin["Units.begin()"]
    Return["return result"]
    
    Start --> GetPortB
    GetPortB --> CheckPortB
    
    CheckPortB -->|"pin >= 0"| UsePortB
    CheckPortB -->|"pin < 0"| WireEnd
    
    WireEnd --> GetPortA
    GetPortA --> UsePortA
    
    UsePortB --> CheckHAL
    UsePortA --> CheckHAL
    
    CheckHAL -->|true| ReturnFalse
    CheckHAL -->|false| AddGPIO
    
    AddGPIO --> UnitsBegin
    UnitsBegin --> Return
```

**Diagram: GPIOComponentTestBase Pin Selection Logic**

**Primary Path**: Attempts to use Port B pins (`port_b_in`, `port_b_out`)

**Fallback Path**: If Port B is unavailable (pins return negative values), the framework:
1. Calls `Wire.end()` to release Port A from I2C usage
2. Uses Port A pins (`port_a_pin1`, `port_a_pin2`) for GPIO

This fallback enables GPIO testing on boards where Port B is not available but Port A can be repurposed.

**Note**: M5HAL backend support for GPIO is not yet implemented (returns `false`).

**Sources:** [src/googletest/test_template.hpp:113-171]()

---

## UARTComponentTestBase

### Overview

`UARTComponentTestBase` is designed for testing UART-based components using HardwareSerial. It adds an additional pure virtual method `init_serial()` for serial port initialization.

### Additional Abstract Method

In addition to the common `is_using_hal()` and `get_instance()` methods, `UARTComponentTestBase` requires:

```cpp
virtual HardwareSerial* init_serial() = 0;
```

This method allows derived test classes to configure and return the appropriate `HardwareSerial` instance (e.g., `Serial1`, `Serial2`) for the component being tested.

### Initialization Sequence

The `begin()` method follows this sequence:

1. Checks `is_using_hal()` - currently returns `false` as M5HAL UART support is not yet implemented
2. Calls `init_serial()` to obtain `HardwareSerial*`
3. Validates that serial pointer is non-null
4. Registers unit with `Units.add(*unit, *serial)`
5. Calls `Units.begin()`

The serial instance is stored in the `serial` member variable for potential use in tests.

**Sources:** [src/googletest/test_template.hpp:174-226]()

---

## Test Helper Functions

### test_periodic_measurement

The test_helper.hpp file provides overloaded `test_periodic_measurement` function templates for validating components that implement periodic measurement patterns (see [Periodic Measurement](#10.1)).

```mermaid
graph LR
    subgraph "Function Variants"
        V1["test_periodic_measurement\n(unit, times, tolerance,\ntimeout_duration, callback,\nskip_after_test)"]
        V2["test_periodic_measurement\n(unit, times, tolerance,\ncallback, skip_after_test)"]
        V3["test_periodic_measurement\n(unit, times,\ncallback, skip_after_test)"]
    end
    
    subgraph "Default Values"
        D1["times = 8"]
        D2["tolerance = 1"]
        D3["timeout = interval * 2 * times"]
        D4["callback = nullptr"]
        D5["skip_after_test = false"]
    end
    
    V3 --> V2
    V2 --> V1
    
    V1 -.uses.- D1
    V1 -.uses.- D2
    V2 -.calculates.- D3
    V1 -.uses.- D4
    V1 -.uses.- D5
    
    note1["Base Implementation:\n- Calls unit->update() in loop\n- Measures update intervals\n- Validates against expected interval\n- Calculates average duration\n- Invokes callback on each update"]
    
    V1 -.behavior.- note1
```

**Diagram: test_periodic_measurement Function Overload Chain**

### Function Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `unit` | `U*` | Pointer to component (must derive from `Component`) |
| `times` | `uint32_t` | Number of update cycles to validate (default: 8) |
| `tolerance` | `uint32_t` | Acceptable deviation in milliseconds from expected interval (default: 1) |
| `timeout_duration` | `uint32_t` | Maximum test duration in milliseconds (default: `interval * 2 * times`) |
| `callback` | `void (*)(U*)` | Optional function called after each successful update (default: `nullptr`) |
| `skip_after_test` | `bool` | If `true`, skips EXPECT assertions (default: `false`) |

### Validation Logic

The base implementation performs the following validation:

1. **Interval Measurement**: Captures timestamp via `unit->updatedMillis()` after each update
2. **Duration Calculation**: Computes elapsed time between consecutive updates
3. **Average Calculation**: Accumulates durations and divides by count
4. **Timeout Protection**: Ensures test terminates after `timeout_duration` milliseconds
5. **Assertions** (if `skip_after_test` is `false`):
   - `EXPECT_EQ(cnt, 0U)`: All expected updates occurred
   - `EXPECT_EQ(avgCnt, times - 1)`: Correct number of interval measurements
   - `EXPECT_LE(avg, interval + tolerance)`: Average interval within tolerance

### Return Value

Returns the average measured interval in milliseconds, or `0` if `skip_after_test` is `true`.

**Sources:** [src/googletest/test_helper.hpp:22-83]()

---

## Usage Example Structure

Typical test implementation using these base classes follows this pattern:

```cpp
// 1. Define test parameter structure
struct TestParam {
    bool use_hal;
    uint8_t address;
    // ... other parameters
};

// 2. Derive from appropriate base class
class MyUnitTest : public m5::unit::googletest::ComponentTestBase<MyUnit, TestParam> {
protected:
    bool is_using_hal() const override {
        return this->GetParam().use_hal;
    }
    
    MyUnit* get_instance() override {
        return new MyUnit(this->GetParam().address);
    }
};

// 3. Define test cases
TEST_P(MyUnitTest, BasicOperation) {
    ASSERT_TRUE(unit->inRange());
    // ... test logic
}

// 4. Instantiate test suite
INSTANTIATE_TEST_SUITE_P(
    Variants,
    MyUnitTest,
    ::testing::Values(
        TestParam{false, 0x50},  // TwoWire backend
        TestParam{true, 0x50}    // M5HAL backend
    )
);
```

This pattern enables parameterized testing across different backends and configurations while reusing common setup/teardown logic.

**Sources:** [src/googletest/test_template.hpp:62-110]()

---

## Summary

The M5UnitUnified test framework provides:

| Component | Purpose |
|-----------|---------|
| `GlobalFixture` | Global test environment setup with TwoWire initialization |
| `ComponentTestBase` | I2C component testing with dual backend support (Wire/M5HAL) |
| `GPIOComponentTestBase` | GPIO/RMT component testing with fallback pin selection |
| `UARTComponentTestBase` | UART component testing with serial port abstraction |
| `test_periodic_measurement` | Helper function for validating periodic update behavior |

All test base classes follow a consistent pattern with `SetUp()`, `TearDown()`, and abstract methods for backend selection and instance creation. This design enables parameterized testing across different hardware backends and configurations while minimizing code duplication.

**Sources:** [src/googletest/test_template.hpp:1-231](), [src/googletest/test_helper.hpp:1-89]()
