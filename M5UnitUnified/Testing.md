M5UnitUnified Testing

# Testing

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [pio_project/boards/m5stack-atoms3r.json](pio_project/boards/m5stack-atoms3r.json)
- [pio_project/boards/m5stack-nanoc6.json](pio_project/boards/m5stack-nanoc6.json)
- [pio_project/boards/m5stick-cplus2.json](pio_project/boards/m5stick-cplus2.json)
- [pio_project/platformio.ini](pio_project/platformio.ini)
- [pio_project/test/unit_unified_test.cpp](pio_project/test/unit_unified_test.cpp)
- [src/googletest/test_helper.hpp](src/googletest/test_helper.hpp)
- [src/googletest/test_template.hpp](src/googletest/test_template.hpp)
- [src/m5_unit_component/adapter_uart.cpp](src/m5_unit_component/adapter_uart.cpp)

</details>



## Purpose and Scope

This document describes the testing infrastructure for M5UnitUnified, including GoogleTest integration, test base classes for different communication protocols, and validation patterns for component consistency. The testing framework provides standardized approaches for validating unit components across I2C, GPIO, and UART interfaces on 14 different M5Stack hardware platforms.

For information about the CI/CD pipeline and automated testing workflows, see [CI/CD Pipeline](#8.1). For details on PlatformIO build configuration and test environments, see [PlatformIO Configuration](#6.1).

---

## Testing Infrastructure Overview

M5UnitUnified employs GoogleTest as its primary testing framework, with a specialized architecture that supports embedded hardware testing across multiple M5Stack devices. The testing system consists of three layers: test base classes that abstract communication protocols, validation tests that verify component properties, and a PlatformIO-based build matrix that executes tests on 14 different hardware configurations.

### Test Environment Architecture

```mermaid
graph TB
    subgraph "Test Source Layer"
        TEST_CPP["unit_unified_test.cpp<br/>Component validation tests<br/>each_unit_test pattern"]
        UNIT_TESTS["Individual Unit Tests<br/>Protocol-specific tests<br/>Hardware integration tests"]
    end
    
    subgraph "Test Framework Layer"
        GTEST["GoogleTest Framework<br/>googletest@1.12.1<br/>TEST/EXPECT macros"]
        
        GLOBAL_FIX["GlobalFixture<FREQ, WNUM><br/>Wire initialization<br/>Pin configuration<br/>Environment setup"]
        
        COMP_BASE["ComponentTestBase<U, TP><br/>I2C component testing<br/>Wire or M5HAL backend"]
        
        GPIO_BASE["GPIOComponentTestBase<U, TP><br/>GPIO/RMT component testing<br/>Pin assignment"]
        
        UART_BASE["UARTComponentTestBase<U, TP><br/>UART component testing<br/>HardwareSerial backend"]
        
        TEST_HELPER["test_periodic_measurement<br/>Timing validation<br/>Update cycle testing"]
    end
    
    subgraph "Component Layer"
        COMPONENTS["40+ Unit Components<br/>UnitSCD40, UnitHEART, etc.<br/>m5::unit::Component derived"]
        
        ADAPTERS["Adapter Implementations<br/>AdapterI2C, AdapterGPIO<br/>AdapterUART, AdapterSPI"]
    end
    
    subgraph "Hardware Layer"
        M5DEVICES["14 M5Stack Boards<br/>Core, Core2, CoreS3<br/>Atom, Dial, NanoC6, etc."]
        
        COMM_HW["Communication Hardware<br/>TwoWire, HardwareSerial<br/>GPIO, RMT, M5HAL"]
    end
    
    subgraph "Build System"
        PIO_INI["platformio.ini<br/>14 test_* environments<br/>test_framework = googletest"]
        
        TEST_FILTER["test_filter = embedded/test_update<br/>test_ignore = native/*<br/>test_speed = 115200"]
        
        BUILD_MATRIX["Build Matrix<br/>test_Core, test_CoreS3<br/>test_AtomS3, test_NanoC6, etc."]
    end
    
    TEST_CPP --> GTEST
    UNIT_TESTS --> GTEST
    
    TEST_CPP --> COMP_BASE
    TEST_CPP --> GPIO_BASE
    TEST_CPP --> UART_BASE
    
    UNIT_TESTS --> TEST_HELPER
    
    GTEST --> GLOBAL_FIX
    
    COMP_BASE --> COMPONENTS
    GPIO_BASE --> COMPONENTS
    UART_BASE --> COMPONENTS
    
    COMPONENTS --> ADAPTERS
    ADAPTERS --> COMM_HW
    COMM_HW --> M5DEVICES
    
    PIO_INI --> TEST_FILTER
    PIO_INI --> BUILD_MATRIX
    BUILD_MATRIX --> M5DEVICES
    
    GLOBAL_FIX -.initializes.-> COMM_HW
```

**Test Infrastructure Architecture**

The testing system integrates GoogleTest with embedded hardware through specialized test base classes. `GlobalFixture` configures Wire communication before any tests run, while the three test base classes (`ComponentTestBase`, `GPIOComponentTestBase`, `UARTComponentTestBase`) provide protocol-specific setup and teardown. PlatformIO configuration defines 14 test environments, each targeting a specific M5Stack board, ensuring comprehensive hardware coverage.

**Sources:** [pio_project/test/unit_unified_test.cpp:1-170](), [src/googletest/test_template.hpp:1-231](), [pio_project/platformio.ini:1-274]()

---

## Test Framework Components

### GoogleTest Integration

M5UnitUnified uses GoogleTest version 1.12.1 for embedded testing. The framework is configured in PlatformIO using the `test_framework = googletest` directive and `test_build_src = true` to include source files during test compilation.

```mermaid
graph LR
    subgraph "PlatformIO Configuration"
        ENV_BASE["[env] Base<br/>test_framework = googletest<br/>test_build_src = true<br/>lib_deps = google/googletest@1.12.1"]
        
        M5BASE["[m5base]<br/>test_speed = 115200<br/>test_filter = embedded/test_update<br/>test_ignore = native/*"]
        
        TEST_ENV["[env:test_Core]<br/>[env:test_CoreS3]<br/>[env:test_AtomS3]<br/>etc. (14 environments)"]
    end
    
    subgraph "Test Execution"
        SERIAL_MONITOR["Serial Monitor<br/>115200 baud<br/>Test output stream"]
        
        FILTER["Test Filter<br/>embedded/test_update<br/>Selects embedded tests"]
        
        RUNNER["GoogleTest Runner<br/>Executes TEST() macros<br/>Reports pass/fail"]
    end
    
    ENV_BASE --> M5BASE
    M5BASE --> TEST_ENV
    
    TEST_ENV --> FILTER
    FILTER --> RUNNER
    RUNNER --> SERIAL_MONITOR
```

**GoogleTest Configuration Flow**

Each test environment extends `m5base`, which sets `test_speed = 115200` for serial output and `test_filter = embedded/test_update` to run embedded tests while ignoring native tests. The test framework compiles test source files alongside library sources due to `test_build_src = true`.

**Sources:** [pio_project/platformio.ini:7-11](), [pio_project/platformio.ini:45-56](), [pio_project/platformio.ini:188-190](), [pio_project/platformio.ini:205-273]()

---

### GlobalFixture: Environment Setup

The `GlobalFixture<FREQ, WNUM>` class performs one-time initialization before all tests execute. It configures the TwoWire interface with appropriate pins and frequency.

```mermaid
classDiagram
    class GlobalFixture~FREQ, WNUM~ {
        +void SetUp()
        -static_assert WNUM < 2
    }
    
    class Environment {
        <<testing::Environment>>
        +SetUp()
        +TearDown()
    }
    
    GlobalFixture~FREQ, WNUM~ --|> Environment
    
    note for GlobalFixture "Template Parameters:<br/>FREQ: Wire frequency (Hz)<br/>WNUM: Wire instance (0 or 1)<br/><br/>ESP32C6: Only Wire (WNUM=0)<br/>Other ESP32: Wire and Wire1"
```

**GlobalFixture Class Hierarchy**

`GlobalFixture` is a templated class that extends `::testing::Environment`. The `FREQ` parameter specifies the I2C clock frequency, and `WNUM` selects which Wire instance to use. A static assertion ensures `WNUM < 2` since most ESP32 variants support at most two Wire instances.

**Sources:** [src/googletest/test_template.hpp:27-54]()

#### GlobalFixture Implementation Details

The `SetUp()` method retrieves SDA and SCL pin numbers from M5Unified, terminates any existing Wire initialization, and reinitializes Wire with the specified frequency:

| Step | Action | Code Reference |
|------|--------|----------------|
| 1 | Get pin numbers | `M5.getPin(m5::pin_name_t::port_a_sda)` |
| 2 | Select Wire instance | `TwoWire* w[2] = {&Wire, &Wire1}` |
| 3 | Check initialization | `i2cIsInit(WNUM)` |
| 4 | Terminate if needed | `w[WNUM]->end()` |
| 5 | Begin Wire | `w[WNUM]->begin(pin_num_sda, pin_num_scl, FREQ)` |

ESP32-C6 devices only support a single Wire instance, so the implementation conditionally compiles: `TwoWire* w[1] = {&Wire}` when `CONFIG_IDF_TARGET_ESP32C6` is defined.

**Sources:** [src/googletest/test_template.hpp:38-53]()

---

### Test Base Classes

M5UnitUnified provides three test base classes corresponding to the three primary communication protocols: I2C, GPIO, and UART. Each class is templated on the unit type `U` and test parameter type `TP`.

```mermaid
graph TB
    subgraph "Test Base Class Hierarchy"
        COMPONENT["m5::unit::Component<br/>Base unit class"]
        
        TEST_PARAM["TestWithParam<TP><br/>GoogleTest parameterized test base"]
        
        COMP_TEST["ComponentTestBase<U, TP><br/>━━━━━━━━━━━━━━━━━━━━<br/>For I2C units<br/>Supports Wire or M5HAL<br/>virtual get_instance()<br/>virtual is_using_hal()"]
        
        GPIO_TEST["GPIOComponentTestBase<U, TP><br/>━━━━━━━━━━━━━━━━━━━━<br/>For GPIO/RMT units<br/>Pins from PortA or PortB<br/>virtual get_instance()<br/>virtual is_using_hal()"]
        
        UART_TEST["UARTComponentTestBase<U, TP><br/>━━━━━━━━━━━━━━━━━━━━<br/>For UART units<br/>HardwareSerial backend<br/>virtual init_serial()<br/>virtual is_using_hal()"]
    end
    
    subgraph "Common Members"
        UNIT_PTR["std::unique_ptr<U> unit<br/>Component instance"]
        
        UNIT_STR["std::string ustr<br/>Unit description string"]
        
        UNITS_MGR["m5::unit::UnitUnified Units<br/>Manager instance"]
    end
    
    subgraph "Virtual Methods"
        GET_INST["virtual U* get_instance() = 0<br/>Instantiate component"]
        
        IS_HAL["virtual bool is_using_hal() = 0<br/>Wire vs M5HAL decision"]
        
        INIT_SERIAL["virtual HardwareSerial* init_serial() = 0<br/>UART-specific: serial setup"]
    end
    
    TEST_PARAM --> COMP_TEST
    TEST_PARAM --> GPIO_TEST
    TEST_PARAM --> UART_TEST
    
    COMPONENT -.U must derive from.-> COMP_TEST
    COMPONENT -.U must derive from.-> GPIO_TEST
    COMPONENT -.U must derive from.-> UART_TEST
    
    COMP_TEST --> UNIT_PTR
    COMP_TEST --> UNIT_STR
    COMP_TEST --> UNITS_MGR
    
    GPIO_TEST --> UNIT_PTR
    GPIO_TEST --> UNIT_STR
    GPIO_TEST --> UNITS_MGR
    
    UART_TEST --> UNIT_PTR
    UART_TEST --> UNIT_STR
    UART_TEST --> UNITS_MGR
    
    COMP_TEST --> GET_INST
    COMP_TEST --> IS_HAL
    
    GPIO_TEST --> GET_INST
    GPIO_TEST --> IS_HAL
    
    UART_TEST --> GET_INST
    UART_TEST --> IS_HAL
    UART_TEST --> INIT_SERIAL
```

**Test Base Class Architecture**

Each test base class extends `::testing::TestWithParam<TP>` to support parameterized testing. All three classes share common members (`unit`, `ustr`, `Units`) and require derived classes to implement `get_instance()` and `is_using_hal()`. The UART variant adds `init_serial()` for configuring the serial port. A static assertion ensures that template parameter `U` derives from `m5::unit::Component`.

**Sources:** [src/googletest/test_template.hpp:56-110](), [src/googletest/test_template.hpp:112-171](), [src/googletest/test_template.hpp:173-226]()

---

### ComponentTestBase: I2C Testing

`ComponentTestBase<U, TP>` provides infrastructure for testing I2C-based components with support for both Arduino Wire and M5HAL backends.

```mermaid
sequenceDiagram
    participant Test as "Derived Test Class"
    participant Base as "ComponentTestBase"
    participant Fixture as "SetUp()"
    participant Unit as "Component Instance"
    participant Mgr as "UnitUnified Manager"
    participant Backend as "Wire or M5HAL"
    
    Test->>Base: Test execution starts
    Base->>Fixture: SetUp() called by GoogleTest
    
    Fixture->>Base: get_instance()
    Base-->>Fixture: U* (component instance)
    
    Fixture->>Unit: Assign to unique_ptr
    
    alt Instance creation failed
        Fixture->>Test: FAIL() and GTEST_SKIP()
    end
    
    Fixture->>Base: is_using_hal()
    Base-->>Fixture: true/false
    
    alt Using M5HAL
        Fixture->>Backend: M5.getPin(port_a_sda/scl)
        Fixture->>Backend: m5::hal::bus::i2c::getBus(cfg)
        Fixture->>Mgr: Units.add(*unit, i2c_bus)
    else Using Wire
        Fixture->>Mgr: Units.add(*unit, Wire)
    end
    
    Fixture->>Mgr: Units.begin()
    
    alt begin() failed
        Fixture->>Test: FAIL() and GTEST_SKIP()
    end
    
    Fixture-->>Test: Test body executes
    
    Test->>Base: TearDown() called
```

**ComponentTestBase Test Lifecycle**

GoogleTest calls `SetUp()` before each test. The method invokes `get_instance()` to create the component, constructs a description string using the device name and backend type, then calls the virtual `begin()` method. For M5HAL backend, it retrieves port A pins and creates an I2C bus configuration. For Wire backend, it uses the global `Wire` instance. Both paths register the component with `Units.add()` and initialize with `Units.begin()`. Any failure results in `FAIL()` and `GTEST_SKIP()` to abort the test gracefully.

**Sources:** [src/googletest/test_template.hpp:66-100]()

---

### GPIOComponentTestBase: GPIO Testing

`GPIOComponentTestBase<U, TP>` enables testing of GPIO-based units that use RMT (Remote Control Transceiver) for pulse measurement or digital I/O.

**Pin Selection Strategy:**

| Priority | Port | Pins | Fallback Condition |
|----------|------|------|-------------------|
| Primary | Port B | `port_b_in`, `port_b_out` | Preferred |
| Fallback | Port A | `port_a_pin1`, `port_a_pin2` | If Port B unavailable |

The implementation attempts to use Port B GPIO pins first. If Port B is unavailable (pin numbers < 0), it terminates Wire and falls back to Port A pins. This is necessary because some M5Stack devices share I2C and GPIO functionality on overlapping pins.

**Sources:** [src/googletest/test_template.hpp:142-161]()

---

### UARTComponentTestBase: UART Testing

`UARTComponentTestBase<U, TP>` supports testing of UART-based components. Unlike I2C and GPIO tests, UART tests require an additional virtual method `init_serial()` to configure the `HardwareSerial` instance.

#### UART Test Members

```cpp
std::string ustr{};                    // Device description
std::unique_ptr<U> unit{};             // Component instance
m5::unit::UnitUnified Units;           // Manager
HardwareSerial* serial{};              // Serial port pointer
```

The `begin()` method calls `init_serial()` to obtain a configured `HardwareSerial*`, then registers the component: `Units.add(*unit, *serial)`. M5HAL support for UART is marked as TODO and currently returns `false`.

**Sources:** [src/googletest/test_template.hpp:183-226]()

---

## Component Validation Pattern

### The each_unit_test Function Template

The `each_unit_test<U>()` function template validates component properties and ensures unique identifiers across all units. This pattern is applied to all 40+ unit types in the library.

```mermaid
graph TD
    START["each_unit_test<U>()"]
    
    SCOPED["SCOPED_TRACE(U::name)<br/>Add unit name to trace"]
    
    CREATE["U* unit = new U()<br/>Instantiate component"]
    
    CHECK_PTR["EXPECT_TRUE((bool)unit)<br/>Verify allocation"]
    
    LOG["M5_LOGI address/uid/name"]
    
    STATIC_INST["Compare static vs instance<br/>━━━━━━━━━━━━━━━━━━━━<br/>DEFAULT_ADDRESS == address()<br/>name == deviceName()<br/>uid == identifier()<br/>attr == attribute()"]
    
    EXPECT_EQ["EXPECT_EQ for each property"]
    
    DUP_CHECK["Loop through vec<br/>Check for duplicate UIDs"]
    
    EXPECT_NE["EXPECT_NE(uid, existing_uid)<br/>Ensure uniqueness"]
    
    MOVE_TEST["Test move semantics<br/>━━━━━━━━━━━━━━━━━━━━<br/>Move constructor<br/>Move assignment"]
    
    PUSH["vec.push_back(unit)<br/>Store for future comparisons"]
    
    END["Return"]
    
    START --> SCOPED
    SCOPED --> CREATE
    CREATE --> CHECK_PTR
    CHECK_PTR --> LOG
    LOG --> STATIC_INST
    STATIC_INST --> EXPECT_EQ
    EXPECT_EQ --> DUP_CHECK
    DUP_CHECK --> EXPECT_NE
    EXPECT_NE --> MOVE_TEST
    MOVE_TEST --> PUSH
    PUSH --> END
```

**each_unit_test Validation Flow**

The function performs five validation checks: pointer validity after instantiation, static/instance property consistency, unique identifier collision detection across all previously tested units, move semantics verification, and storage in a global vector for subsequent duplicate checks. This ensures that every unit component has correct static properties, unique identifiers, and proper C++ move support.

**Sources:** [pio_project/test/unit_unified_test.cpp:48-80]()

---

### Property Consistency Validation

Each component declares static class members that should match instance method return values:

| Static Member | Instance Method | Purpose |
|---------------|-----------------|---------|
| `U::DEFAULT_ADDRESS` | `unit->address()` | I2C address |
| `U::name` | `unit->deviceName()` | Human-readable name |
| `U::uid` | `unit->identifier()` | 32-bit unique identifier |
| `U::attr` | `unit->attribute()` | Attribute flags |

The test uses `EXPECT_EQ()` and `EXPECT_STREQ()` to verify these properties match:

```cpp
EXPECT_EQ(+U::DEFAULT_ADDRESS, unit->address());
EXPECT_STREQ(U::name, unit->deviceName());
EXPECT_EQ(U::uid, unit->identifier());
EXPECT_EQ(U::attr, unit->attribute());
```

The unary plus operator `+` on `DEFAULT_ADDRESS` ensures integer promotion for comparison.

**Sources:** [pio_project/test/unit_unified_test.cpp:56-62]()

---

### Unique Identifier Validation

The global vector `std::vector<m5::unit::Component*> vec` accumulates all tested components. For each new unit, the test iterates through existing components and asserts no UID collision:

```cpp
for (auto&& e : vec) {
    EXPECT_NE(unit->identifier(), e->identifier()) 
        << unit->deviceName() << " / " << e->deviceName();
}
```

The stream output operator provides diagnostic information when a collision occurs, displaying both device names involved.

**Sources:** [pio_project/test/unit_unified_test.cpp:64-67]()

---

### Move Semantics Verification

Components must support move construction and move assignment for efficient transfer of ownership:

```cpp
U tmp;
U mc(std::move(tmp));        // Move constructor
U mc2;
mc2 = std::move(mc);         // Move assignment
```

This test ensures components properly implement move semantics, which is critical for operations like `std::vector::emplace_back()` and transferring component ownership.

**Sources:** [pio_project/test/unit_unified_test.cpp:69-77]()

---

### Complete Unit Test Execution

The `TEST(UnitUnified, EachUnit)` test case applies `each_unit_test<>` to all supported unit types:

```mermaid
graph LR
    subgraph "Environmental Units"
        ENV1["UnitSCD40/41"]
        ENV2["UnitSHT30/40"]
        ENV3["UnitENV3/4"]
        ENV4["UnitBME688"]
        ENV5["UnitQMP6988"]
        ENV6["UnitSGP30"]
        ENV7["UnitBMP280"]
    end
    
    subgraph "Measurement Units"
        METER1["UnitADS11XX Series"]
        METER2["UnitAmeter/Vmeter"]
        METER3["UnitKmeterISO"]
        METER4["UnitDualKmeter"]
        METER5["UnitEEPROM"]
    end
    
    subgraph "Hub & Specialized"
        HUB["UnitPCA9548AP"]
        GESTURE["UnitPAJ7620U2"]
        HEART["UnitMAX30100/102"]
        TOF["UnitVL53L0X/1X"]
        WEIGHT["UnitWeightI2C"]
        COLOR["UnitTCS34725"]
    end
    
    subgraph "Interface Units"
        RFID["UnitMFRC522/WS1850S"]
        KEYBOARD["UnitKeyboard variants"]
        CRYPTO["UnitATECC608B"]
        THERMO["UnitMLX90614"]
        DISTANCE["UnitRCWL9620"]
        EXTIO["UnitExtIO2"]
        INFRARED["UnitSTHS34PF80"]
    end
    
    EACH["each_unit_test<U>()"]
    
    ENV1 --> EACH
    ENV2 --> EACH
    ENV3 --> EACH
    ENV4 --> EACH
    ENV5 --> EACH
    ENV6 --> EACH
    ENV7 --> EACH
    
    METER1 --> EACH
    METER2 --> EACH
    METER3 --> EACH
    METER4 --> EACH
    METER5 --> EACH
    
    HUB --> EACH
    GESTURE --> EACH
    HEART --> EACH
    TOF --> EACH
    WEIGHT --> EACH
    COLOR --> EACH
    
    RFID --> EACH
    KEYBOARD --> EACH
    CRYPTO --> EACH
    THERMO --> EACH
    DISTANCE --> EACH
    EXTIO --> EACH
    INFRARED --> EACH
```

**Unit Test Coverage**

The test validates 40+ unit types organized by category: 8 environmental sensors, 5 measurement units, 6 hub/specialized sensors, and 7 interface/communication units. After all tests complete, the vector is cleaned up with `delete e` and `vec.clear()`.

**Sources:** [pio_project/test/unit_unified_test.cpp:85-169]()

---

## Periodic Measurement Testing

The `test_periodic_measurement()` helper function validates that periodic measurement components update at their configured intervals with acceptable tolerance.

### Function Signatures

```cpp
// Full signature with timeout
template <class U>
uint32_t test_periodic_measurement(
    U* unit, 
    const uint32_t times,           // Number of updates to collect
    const uint32_t tolerance,       // Acceptable deviation (ms)
    const uint32_t timeout_duration,// Max wait time (ms)
    void (*callback)(U*),           // Optional callback per update
    const bool skip_after_test      // Skip EXPECT checks
)

// Overload: auto-calculate timeout
template <class U>
uint32_t test_periodic_measurement(
    U* unit,
    const uint32_t times = 8,
    const uint32_t tolerance = 1,
    void (*callback)(U*) = nullptr,
    const bool skip_after_test = false
)

// Overload: simplified with defaults
template <class U>
uint32_t test_periodic_measurement(
    U* unit,
    const uint32_t times = 8,
    void (*callback)(U*) = nullptr,
    const bool skip_after_test = false
)
```

**Sources:** [src/googletest/test_helper.hpp:22-83]()

---

### Timing Validation Algorithm

```mermaid
sequenceDiagram
    participant Test as "Test Code"
    participant Helper as "test_periodic_measurement"
    participant Unit as "Component"
    participant Timer as "Timing Logic"
    
    Test->>Helper: Call with unit, times=8
    Helper->>Unit: unit->interval()
    Helper->>Timer: timeout_at = millis() + timeout
    Helper->>Timer: prev = unit->updatedMillis()
    
    loop While cnt > 0 && !timeout
        Helper->>Unit: unit->update()
        
        alt unit->updated()
            Helper->>Unit: um = unit->updatedMillis()
            
            alt prev != 0
                Helper->>Timer: duration = um - prev
                Helper->>Timer: avg += duration
                Helper->>Timer: avgCnt++
            end
            
            Helper->>Timer: prev = um
            Helper->>Timer: cnt--
            
            opt callback provided
                Helper->>Test: callback(unit)
            end
        end
        
        Helper->>Helper: std::this_thread::yield()
    end
    
    alt !skip_after_test
        Helper->>Helper: EXPECT_EQ(cnt, 0)
        Helper->>Helper: EXPECT_EQ(avgCnt, times-1)
        Helper->>Timer: avg /= avgCnt
        Helper->>Helper: EXPECT_LE(avg, interval+tolerance)
    end
    
    Helper-->>Test: Return average interval
```

**Periodic Measurement Test Flow**

The function polls `unit->update()` until collecting the specified number of updates or reaching timeout. It measures time differences between consecutive `updatedMillis()` values, accumulates them in `avg`, and counts successful measurements in `avgCnt`. After collection, it verifies that all updates occurred (`cnt == 0`), calculates the average interval, and asserts it's within tolerance of the configured interval. The callback parameter allows custom validation logic per update.

**Sources:** [src/googletest/test_helper.hpp:22-74]()

---

## Test Build Matrix

The PlatformIO configuration defines 14 test environments, each targeting a specific M5Stack hardware platform:

| Environment | Board | Platform | Special Configuration |
|-------------|-------|----------|----------------------|
| `test_Core` | m5stack-grey | espressif32 @6.8.1 | Standard Core |
| `test_Core2` | m5stack-core2 | espressif32 @6.8.1 | Touch display |
| `test_CoreS3` | m5stack-cores3 | espressif32 @6.8.1 | ESP32-S3 |
| `test_Fire` | m5stack-fire | espressif32 @6.8.1 | With PSRAM |
| `test_StampS3` | m5stack-stamps3 | espressif32 @6.8.1 | Compact module |
| `test_Dial` | m5stack-stamps3 | espressif32 @6.8.1 | + M5Dial library |
| `test_AtomMatrix` | m5stack-atom | espressif32 @6.8.1 | LED matrix |
| `test_AtomS3` | m5stack-atoms3 | espressif32 @6.8.1 | Atom S3 |
| `test_AtomS3R` | m5stack-atoms3r | espressif32 @6.8.1 | Custom JSON |
| `test_NanoC6` | m5stack-nanoc6 | espressif32 git | ESP32-C6, Custom JSON |
| `test_StickCPlus` | m5stick-c | espressif32 @6.8.1 | Stick form factor |
| `test_StickCPlus2` | m5stick-cplus2 | espressif32 @6.8.1 | Custom JSON |
| `test_Paper` | m5stack-fire | espressif32 @6.8.1 | E-paper display |
| `test_CoreInk` | m5stack-coreink | espressif32 @6.8.1 | E-ink display |

### Custom Board Definitions

Three boards require custom JSON board definitions located in `pio_project/boards/`:

1. **m5stack-atoms3r.json** - AtomS3R with 8MB flash, USB CDC on boot
2. **m5stack-nanoc6.json** - NanoC6 with ESP32-C6 MCU, 4MB flash
3. **m5stick-cplus2.json** - StickCPlus2 with 8MB flash, PSRAM support

Each JSON defines build flags, memory configuration, upload parameters, and MCU variant.

**Sources:** [pio_project/platformio.ini:205-273](), [pio_project/boards/m5stack-atoms3r.json:1-42](), [pio_project/boards/m5stack-nanoc6.json:1-34](), [pio_project/boards/m5stick-cplus2.json:1-41]()

---

## Test Execution Configuration

### Test Framework Settings

The base `[env]` section and `[m5base]` section configure test execution parameters:

```ini
[env]
test_framework = googletest
test_build_src = true

[m5base]
monitor_speed = 115200
test_speed = 115200
test_filter = embedded/test_update
test_ignore = native/*
```

| Setting | Value | Purpose |
|---------|-------|---------|
| `test_framework` | `googletest` | Use GoogleTest framework |
| `test_build_src` | `true` | Compile source files with tests |
| `monitor_speed` | `115200` | Serial monitor baud rate |
| `test_speed` | `115200` | Test output baud rate |
| `test_filter` | `embedded/test_update` | Include only embedded tests |
| `test_ignore` | `native/*` | Exclude native platform tests |

The `lib_deps` section includes GoogleTest 1.12.1 and all M5Unit-* dependencies required for testing components.

**Sources:** [pio_project/platformio.ini:7-11](), [pio_project/platformio.ini:45-52](), [pio_project/platformio.ini:188-190]()

---

## Summary

The M5UnitUnified testing infrastructure provides:

1. **GoogleTest Integration** - Version 1.12.1 with embedded support across 14 M5Stack platforms
2. **Test Base Classes** - `ComponentTestBase`, `GPIOComponentTestBase`, `UARTComponentTestBase` for protocol-specific testing
3. **Global Fixture** - `GlobalFixture<FREQ, WNUM>` for Wire initialization
4. **Validation Pattern** - `each_unit_test<U>()` verifies property consistency and unique identifiers
5. **Timing Helpers** - `test_periodic_measurement()` validates update intervals
6. **Build Matrix** - 14 test environments with hardware-specific configurations
7. **Custom Boards** - JSON definitions for AtomS3R, NanoC6, StickCPlus2

For detailed guidance on writing unit tests, see [Writing Unit Tests](#7.2). For information on component validation tests, see [Component Validation Tests](#7.3).
