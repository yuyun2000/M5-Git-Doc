M5UnitUnified Component Validation Tests

# Component Validation Tests

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [pio_project/boards/m5stack-atoms3r.json](pio_project/boards/m5stack-atoms3r.json)
- [pio_project/boards/m5stack-nanoc6.json](pio_project/boards/m5stack-nanoc6.json)
- [pio_project/boards/m5stick-cplus2.json](pio_project/boards/m5stick-cplus2.json)
- [pio_project/platformio.ini](pio_project/platformio.ini)
- [pio_project/test/unit_unified_test.cpp](pio_project/test/unit_unified_test.cpp)

</details>



## Purpose and Scope

This page documents the component validation test suite implemented in [pio_project/test/unit_unified_test.cpp](). This test validates fundamental invariants across all M5UnitUnified components: static member consistency, unique identifier (UID) collision detection, and move semantics correctness. These tests ensure that every component in the ecosystem can be safely registered with `UnitUnified` without configuration conflicts.

For information about the GoogleTest framework setup and base test classes, see [Test Framework](#7.1). For guidance on writing component-specific tests, see [Writing Unit Tests](#7.2).

**Sources:** [pio_project/test/unit_unified_test.cpp:1-169]()

---

## Static Member Validation

Every component class derived from `m5::unit::Component` must expose four static members that provide compile-time metadata. The `each_unit_test<U>()` template function at [pio_project/test/unit_unified_test.cpp:48-80]() validates that these static members match the values returned by corresponding instance methods:

| Static Member | Instance Method | Purpose |
|---------------|----------------|---------|
| `U::DEFAULT_ADDRESS` | `unit->address()` | I2C address (0 for non-I2C units) |
| `U::name` | `unit->deviceName()` | Human-readable unit name |
| `U::uid` | `unit->identifier()` | 32-bit unique identifier |
| `U::attr` | `unit->attribute()` | Component attributes bitfield |

This validation catches several potential errors:
- **Builder macro failures**: If the builder macro (see [Builder Macros](#10.4)) generates incorrect static members
- **Constructor errors**: If the component constructor fails to initialize base class properly
- **Inconsistent metadata**: If manual implementations diverge from static declarations

```mermaid
graph TB
    TEMPLATE["template &lt;class U&gt;<br/>void each_unit_test()"]
    
    INSTANTIATE["U* unit = new U();<br/>line 53"]
    
    EXPECT_TRUE["EXPECT_TRUE((bool)unit);<br/>line 54"]
    
    LOG["M5_LOGI('>>%02XH %08X [%s]',<br/>U::DEFAULT_ADDRESS,<br/>U::uid, U::name);<br/>line 56"]
    
    CHECK_ADDR["EXPECT_EQ(<br/>+U::DEFAULT_ADDRESS,<br/>unit-&gt;address());<br/>line 59"]
    
    CHECK_NAME["EXPECT_STREQ(<br/>U::name,<br/>unit-&gt;deviceName());<br/>line 60"]
    
    CHECK_UID["EXPECT_EQ(<br/>U::uid,<br/>unit-&gt;identifier());<br/>line 61"]
    
    CHECK_ATTR["EXPECT_EQ(<br/>U::attr,<br/>unit-&gt;attribute());<br/>line 62"]
    
    TEMPLATE --> INSTANTIATE
    INSTANTIATE --> EXPECT_TRUE
    EXPECT_TRUE --> LOG
    LOG --> CHECK_ADDR
    CHECK_ADDR --> CHECK_NAME
    CHECK_NAME --> CHECK_UID
    CHECK_UID --> CHECK_ATTR
```

**Static Member Validation Flow**: Each assertion at lines 59-62 compares class static members against instance method return values using GoogleTest macros.

**Sources:** [pio_project/test/unit_unified_test.cpp:48-62]()
</thinking>

<old_str>
## Unique Identifier System

### UID Purpose and Collision Prevention

The `uid` field is a 32-bit hash uniquely identifying each component type. The `UnitUnified` manager uses UIDs to differentiate units when multiple instances of different types share the same I2C address or when building hierarchical topologies (see [Parent-Child Hierarchies](#3.4)).

The test maintains a global vector `vec` accumulating all instantiated components and validates that no two units share the same UID:

```mermaid
graph LR
    VEC["std::vector&lt;Component*&gt; vec<br/>(global accumulator)"]
    
    UNIT1["UnitSCD40"]
    UNIT2["UnitSHT30"]
    UNIT3["UnitBME688"]
    UNITN["... 40+ more units"]
    
    CHECK["For each new unit:<br/>Compare uid with all existing"]
    
    FAIL["EXPECT_NE fails<br/>Reports duplicate UIDs<br/>Shows both device names"]
    
    UNIT1 --> VEC
    UNIT2 --> VEC
    UNIT3 --> VEC
    UNITN --> VEC
    
    VEC --> CHECK
    
    CHECK -->|"Duplicate found"| FAIL
    
    style FAIL fill:#f9f9f9,stroke:#333,stroke-width:2px
```

**UID Collision Detection**: The test checks each new component against all previously tested components to ensure system-wide uniqueness.

The collision check at [pio_project/test/unit_unified_test.cpp:64-67]() reports both conflicting device names when a duplicate is found:

```cpp
for (auto&& e : vec) {
    EXPECT_NE(unit->identifier(), e->identifier()) 
        << unit->deviceName() << " / " << e->deviceName();
}
```

This is critical because UID collisions would cause `UnitUnified` to misidentify components during operations like channel selection or adapter sharing.

**Sources:** [pio_project/test/unit_unified_test.cpp:46-80]()
</str>

<new_str>
## Unique Identifier System

### UID Purpose and Collision Prevention

The `uid` field is a 32-bit hash uniquely identifying each component type. The `UnitUnified` manager uses UIDs to differentiate units when multiple instances of different types share the same I2C address or when building hierarchical topologies (see [Parent-Child Hierarchies](#3.4)).

The test maintains a global vector `std::vector<m5::unit::Component*> vec` at [pio_project/test/unit_unified_test.cpp:46]() that accumulates all instantiated components and validates that no two units share the same UID:

```mermaid
graph TB
    VEC["std::vector&lt;Component*&gt; vec<br/>line 46"]
    
    EACH_UNIT["each_unit_test&lt;UnitSCD40&gt;()"]
    INSTANTIATE["unit = new UnitSCD40()"]
    
    LOOP_START["for (auto&amp;&amp; e : vec)"]
    
    EXPECT_NE["EXPECT_NE(<br/>unit-&gt;identifier(),<br/>e-&gt;identifier())<br/>&lt;&lt; unit-&gt;deviceName()<br/>&lt;&lt; ' / '<br/>&lt;&lt; e-&gt;deviceName();<br/>lines 66-67"]
    
    PUSH["vec.push_back(unit);<br/>line 79"]
    
    NEXT["each_unit_test&lt;UnitSCD41&gt;()"]
    
    CLEANUP["for (auto&amp;&amp; e : vec)<br/>delete e;<br/>vec.clear();<br/>lines 165-168"]
    
    EACH_UNIT --> INSTANTIATE
    INSTANTIATE --> LOOP_START
    LOOP_START --> EXPECT_NE
    EXPECT_NE --> PUSH
    PUSH --> VEC
    VEC --> NEXT
    NEXT -.47 components.-> CLEANUP
```

**UID Collision Detection Flow**: Each component's `identifier()` is compared against all previously tested components in the global `vec` vector before being added.

The collision check at [pio_project/test/unit_unified_test.cpp:65-67]() reports both conflicting device names when a duplicate is found:

```cpp
for (auto&& e : vec) {
    EXPECT_NE(unit->identifier(), e->identifier()) 
        << unit->deviceName() << " / " << e->deviceName();
}
```

This is critical because UID collisions would cause `UnitUnified` to misidentify components during operations like channel selection or adapter sharing.

**Sources:** [pio_project/test/unit_unified_test.cpp:46](), [pio_project/test/unit_unified_test.cpp:65-67](), [pio_project/test/unit_unified_test.cpp:79](), [pio_project/test/unit_unified_test.cpp:165-168]()

---

## Unique Identifier System

### UID Purpose and Collision Prevention

The `uid` field is a 32-bit hash uniquely identifying each component type. The `UnitUnified` manager uses UIDs to differentiate units when multiple instances of different types share the same I2C address or when building hierarchical topologies (see [Parent-Child Hierarchies](#3.4)).

The test maintains a global vector `vec` accumulating all instantiated components and validates that no two units share the same UID:

```mermaid
graph LR
    VEC["std::vector&lt;Component*&gt; vec<br/>(global accumulator)"]
    
    UNIT1["UnitSCD40"]
    UNIT2["UnitSHT30"]
    UNIT3["UnitBME688"]
    UNITN["... 40+ more units"]
    
    CHECK["For each new unit:<br/>Compare uid with all existing"]
    
    FAIL["EXPECT_NE fails<br/>Reports duplicate UIDs<br/>Shows both device names"]
    
    UNIT1 --> VEC
    UNIT2 --> VEC
    UNIT3 --> VEC
    UNITN --> VEC
    
    VEC --> CHECK
    
    CHECK -->|"Duplicate found"| FAIL
    
    style FAIL fill:#f9f9f9,stroke:#333,stroke-width:2px
```

**UID Collision Detection**: The test checks each new component against all previously tested components to ensure system-wide uniqueness.

The collision check at [pio_project/test/unit_unified_test.cpp:64-67]() reports both conflicting device names when a duplicate is found:

```cpp
for (auto&& e : vec) {
    EXPECT_NE(unit->identifier(), e->identifier()) 
        << unit->deviceName() << " / " << e->deviceName();
}
```

This is critical because UID collisions would cause `UnitUnified` to misidentify components during operations like channel selection or adapter sharing.

**Sources:** [pio_project/test/unit_unified_test.cpp:46-80]()

---

## Move Semantics Validation

Components must support move operations to enable efficient registration with `UnitUnified` and transfer between containers. The test validates both move constructor and move assignment:

```mermaid
sequenceDiagram
    participant Test as each_unit_test&lt;U&gt;
    participant Tmp as U tmp
    participant MC as U mc
    participant MC2 as U mc2
    
    rect rgb(245, 245, 245)
        Note over Test,MC2: Move Constructor Test
        Test->>Tmp: Default construct
        Test->>MC: U mc(std::move(tmp))
        Note over Tmp: tmp is now in moved-from state
    end
    
    rect rgb(245, 245, 245)
        Note over Test,MC2: Move Assignment Test
        Test->>MC2: Default construct
        Test->>MC2: mc2 = std::move(mc)
        Note over MC: mc is now in moved-from state
    end
    
    rect rgb(245, 245, 245)
        Note over Test,MC2: Automatic Cleanup
        Note over Test,MC2: All objects destroyed at scope exit<br/>Validates destructor safety
    end
```

**Move Semantics Validation Flow**: Tests verify both move operations complete without errors and that moved-from objects can be safely destroyed.

The test block at [pio_project/test/unit_unified_test.cpp:69-77]() creates temporary objects specifically to exercise move operations:

- **Move constructor test**: `U mc(std::move(tmp))` transfers ownership from `tmp` to `mc`
- **Move assignment test**: `mc2 = std::move(mc)` transfers ownership from `mc` to `mc2`
- **Implicit validation**: All objects are destroyed at scope exit, ensuring moved-from objects are in valid states

This prevents subtle bugs like double-deletion of adapter shared pointers or corrupted linked list pointers in parent-child hierarchies.

**Sources:** [pio_project/test/unit_unified_test.cpp:69-77]()

---

## Test Template Structure

### The `each_unit_test` Function

The core validation logic is implemented as a template function that accepts any component type:

```mermaid
graph TB
    TEMPLATE["template &lt;class U&gt;<br/>void each_unit_test()"]
    
    SCOPED["SCOPED_TRACE(U::name)"]
    
    ALLOC["U* unit = new U()"]
    ASSERT["EXPECT_TRUE((bool)unit)"]
    
    LOG["M5_LOGI: Display address, uid, name"]
    
    VALIDATE_STATIC["Validate static members<br/>vs instance methods"]
    
    CHECK_DUPES["Check UID against vec<br/>for duplicates"]
    
    MOVE_TEST["Test move constructor<br/>and move assignment"]
    
    STORE["vec.push_back(unit)"]
    
    TEMPLATE --> SCOPED
    SCOPED --> ALLOC
    ALLOC --> ASSERT
    ASSERT --> LOG
    LOG --> VALIDATE_STATIC
    VALIDATE_STATIC --> CHECK_DUPES
    CHECK_DUPES --> MOVE_TEST
    MOVE_TEST --> STORE
    
    style TEMPLATE fill:#f9f9f9,stroke:#333,stroke-width:2px
```

**Template Function Flow**: `each_unit_test<U>()` executes a standardized validation sequence for any component type.

The function uses `SCOPED_TRACE(U::name)` to ensure that test failures clearly identify which component failed, even when multiple assertions fail in sequence.

**Sources:** [pio_project/test/unit_unified_test.cpp:48-80]()

### Test Execution Pattern

The main test function `TEST(UnitUnified, EachUnit)` at [pio_project/test/unit_unified_test.cpp:85-169]() calls `each_unit_test<U>()` for every supported component type:

```mermaid
graph TB
    TEST_MACRO["TEST(UnitUnified, EachUnit)<br/>line 85"]
    
    ENV_CAT["// ENV category (lines 88-97)"]
    ENV1["each_unit_test&lt;m5::unit::UnitSCD40&gt;();<br/>line 88"]
    ENV2["each_unit_test&lt;m5::unit::UnitSCD41&gt;();<br/>line 89"]
    ENV10["each_unit_test&lt;m5::unit::UnitENV4&gt;();<br/>line 97"]
    
    METER_CAT["// METER category (lines 100-107)"]
    METER1["each_unit_test&lt;m5::unit::UnitADS1113&gt;();<br/>line 100"]
    
    OTHER_CAT["// 14 more categories<br/>HUB, GESTURE, HEART,<br/>TOF, WEIGHT, ANADIG,<br/>COLOR, THERMO, DISTANCE,<br/>EXTIO, INFRARED, CRYPTO,<br/>RFID, KEYBOARD"]
    
    CLEANUP["for (auto&amp;&amp; e : vec) {<br/>    delete e;<br/>}<br/>vec.clear();<br/>lines 165-168"]
    
    TEST_MACRO --> ENV_CAT
    ENV_CAT --> ENV1
    ENV1 --> ENV2
    ENV2 -.-> ENV10
    ENV10 --> METER_CAT
    METER_CAT --> METER1
    METER1 -.-> OTHER_CAT
    OTHER_CAT --> CLEANUP
```

**Test Execution Order**: Each `each_unit_test<U>()` call validates one component type in sequence, with final cleanup at lines 165-168.

This pattern enables comprehensive testing with minimal code duplication—adding a new component requires only one additional template instantiation line.

**Sources:** [pio_project/test/unit_unified_test.cpp:85-169]()

---

## Tested Components

The test validates 47 component types across 16 categories. This table shows the complete test coverage:

| Category | Component Classes | Count |
|----------|------------------|-------|
| **ENV** | `UnitSCD40`, `UnitSCD41`, `UnitSHT30`, `UnitQMP6988`, `UnitENV3`, `UnitBME688`, `UnitSGP30`, `UnitSHT40`, `UnitBMP280`, `UnitENV4` | 10 |
| **METER** | `UnitADS1113`, `UnitADS1114`, `UnitADS1115`, `UnitEEPROM`, `UnitAmeter`, `UnitVmeter`, `UnitKmeterISO`, `UnitDualKmeter` | 8 |
| **HUB** | `UnitPCA9548AP` | 1 |
| **GESTURE** | `UnitPAJ7620U2` | 1 |
| **HEART** | `UnitMAX30100`, `UnitMAX30102` | 2 |
| **TOF** | `UnitVL53L0X`, `UnitVL53L1X` | 2 |
| **WEIGHT** | `UnitWeightI2C`, `UnitMiniScales` | 2 |
| **ANADIG** | `UnitMCP4725`, `UnitGP8413`, `UnitADS11XX`, `UnitADS1110`, `UnitADS1100` | 5 |
| **COLOR** | `UnitTCS34725` | 1 |
| **THERMO** | `UnitMLX90614`, `UnitMLX90614BAA`, `UnitNCIR2` | 3 |
| **DISTANCE** | `UnitRCWL9620` | 1 |
| **EXTIO** | `UnitExtIO2` | 1 |
| **INFRARED** | `UnitSTHS34PF80` | 1 |
| **CRYPTO** | `UnitATECC608B`, `UnitATECC608B_TNGTLS` | 2 |
| **RFID** | `UnitMFRC522`, `UnitWS1850S` | 2 |
| **KEYBOARD** | `UnitKeyboard`, `UnitKeyboardBitwise`, `UnitCardKB`, `UnitFacesQWERTY` | 4 |

**Total Validated Components**: 47 distinct unit types

### Category-Specific Validation

The test organizes component validation by functional category, making it easy to identify which unit types have been tested:

```mermaid
graph TB
    TEST["TEST(UnitUnified, EachUnit)<br/>line 85"]
    
    ENV["ENV (10 units)<br/>lines 88-97"]
    ENV_SCD40["UnitSCD40<br/>line 88"]
    ENV_SCD41["UnitSCD41<br/>line 89"]
    ENV_ENV4["UnitENV4<br/>line 97"]
    
    METER["METER (8 units)<br/>lines 100-107"]
    METER_ADS["UnitADS1113/14/15<br/>lines 100-102"]
    METER_DUAL["UnitDualKmeter<br/>line 107"]
    
    HUB["HUB (1 unit)<br/>line 110"]
    HUB_PCA["UnitPCA9548AP<br/>line 110"]
    
    KEYBOARD["KEYBOARD (4 units)<br/>lines 160-163"]
    KB_STD["UnitKeyboard<br/>line 160"]
    KB_CARD["UnitCardKB<br/>line 162"]
    
    CLEANUP["for (auto&amp;&amp; e : vec)<br/>    delete e;<br/>vec.clear();<br/>lines 165-168"]
    
    TEST --> ENV
    ENV --> ENV_SCD40
    ENV --> ENV_SCD41
    ENV --> ENV_ENV4
    
    TEST --> METER
    METER --> METER_ADS
    METER --> METER_DUAL
    
    TEST --> HUB
    HUB --> HUB_PCA
    
    TEST --> KEYBOARD
    KEYBOARD --> KB_STD
    KEYBOARD --> KB_CARD
    
    ENV -.12 more categories.-> CLEANUP
```

**Category-Based Test Organization**: Each functional category groups related units, with line number annotations showing where each test call appears.

**Sources:** [pio_project/test/unit_unified_test.cpp:85-169]()

---

## Test Execution Environment

### PlatformIO Integration

The component validation test runs on all 14 supported M5Stack devices via PlatformIO test environments. Each environment is configured in [pio_project/platformio.ini]():

```mermaid
graph TB
    ENV_SECTION["[env] section<br/>test_framework = googletest<br/>test_build_src = true"]
    
    TEST_FW["[test_fw]<br/>google/googletest@1.12.1"]
    
    subgraph DEVICE_ENVS["Device Test Environments"]
        CORE["env:test_Core<br/>extends Core + option_release"]
        CORES3["env:test_CoreS3<br/>extends CoreS3 + option_release"]
        ATOMS3["env:test_AtomS3<br/>extends AtomS3 + option_release"]
        NANOC6["env:test_NanoC6<br/>extends NanoC6 + option_release"]
        MORE["10 more test environments"]
    end
    
    TEST_FILTER["test_filter = embedded/test_update<br/>test_ignore = native/*"]
    
    TEST_FILE["test/unit_unified_test.cpp"]
    
    ENV_SECTION --> TEST_FW
    TEST_FW --> DEVICE_ENVS
    DEVICE_ENVS --> TEST_FILTER
    TEST_FILTER --> TEST_FILE
    
    style ENV_SECTION fill:#f9f9f9,stroke:#333,stroke-width:2px
```

**Test Environment Configuration**: GoogleTest framework is configured globally and applied to 14 device-specific test targets.

### Key Configuration Details

- **Test framework**: GoogleTest 1.12.1 ([pio_project/platformio.ini:10-11]())
- **Build source with tests**: `test_build_src = true` ensures library sources are compiled ([pio_project/platformio.ini:11]())
- **Test filter**: `test_filter = embedded/test_update` limits execution to embedded tests ([pio_project/platformio.ini:50]())
- **Library dependencies**: All 16 M5Unit libraries are included ([pio_project/platformio.ini:18-36]())

### Running the Tests

Execute component validation tests using PlatformIO CLI:

```bash
# Run on specific device
pio test -e test_CoreS3

# Run on all devices
pio test

# Run with verbose output
pio test -v -e test_Core
```

The test output shows each component's address, UID, and name via the `M5_LOGI` statement at [pio_project/test/unit_unified_test.cpp:56]().

**Sources:** [pio_project/platformio.ini:7-274](), [pio_project/platformio.ini:188-189](), [pio_project/platformio.ini:205-273]()

---

## Custom Board Support

Three M5Stack boards require custom JSON configuration files for testing:

### AtomS3R Configuration

[pio_project/boards/m5stack-atoms3r.json]() defines ESP32-S3 with 8MB flash and PSRAM:

| Property | Value |
|----------|-------|
| MCU | `esp32s3` |
| Flash Size | 8MB |
| Memory Type | `qio_opi` |
| USB CDC | Enabled on boot |
| Build Flags | `-DARDUINO_M5STACK_ATOMS3R`, `-DBOARD_HAS_PSRAM` |

### StickCPlus2 Configuration

[pio_project/boards/m5stick-cplus2.json]() defines ESP32 with 8MB flash:

| Property | Value |
|----------|-------|
| MCU | `esp32` |
| Flash Size | 8MB |
| Partitions | `default_8MB.csv` |
| PSRAM | Enabled with cache fix strategy |
| Build Flags | `-DM5STACK_M5STICK_CPLUS2`, `-DBOARD_HAS_PSRAM` |

### NanoC6 Configuration

[pio_project/boards/m5stack-nanoc6.json]() defines ESP32-C6 (RISC-V architecture):

| Property | Value |
|----------|-------|
| MCU | `esp32c6` |
| Flash Size | 4MB |
| Flash Mode | `qio` |
| Build Flags | `-DARDUINO_M5STACK_NANOC6` |

The NanoC6 environment uses a custom platform package to support the ESP32-C6 chip family ([pio_project/platformio.ini:108-118]()):

```ini
[NanoC6]
board = m5stack-nanoc6
platform = https://github.com/platformio/platform-espressif32.git
platform_packages =
    platformio/framework-arduinoespressif32 @ https://github.com/espressif/arduino-esp32.git#3.0.7
    platformio/framework-arduinoespressif32-libs @ https://github.com/espressif/esp32-arduino-libs.git#idf-release/v5.1
lib_ignore = ${env.lib_ignore}
  bsec2
```

**Sources:** [pio_project/boards/m5stack-atoms3r.json:1-42](), [pio_project/boards/m5stick-cplus2.json:1-41](), [pio_project/boards/m5stack-nanoc6.json:1-34](), [pio_project/platformio.ini:108-118]()

---

## Test Output and Diagnostics

### Success Output Format

When all validations pass, the test produces output showing each component's metadata:

```
[==========] Running 1 test from 1 test suite.
[----------] Global test environment set-up.
[----------] 1 test from UnitUnified
[ RUN      ] UnitUnified.EachUnit
>>61H 0F8C4061 [SCD40]
>>61H 0F8C4162 [SCD41]
>>44H 44303348 [SHT30]
...
>>00H 52434338 [RCWL9620]
>>20H 4F584532 [ExtIO2]
>>5AH 50463830 [STHS34PF80]
[ PASSED   ] UnitUnified.EachUnit (123 ms)
[----------] 1 test from UnitUnified (123 ms total)
```

The log format `>>ADDRESS UID [NAME]` shows:
- Hexadecimal I2C address (00H for non-I2C)
- 32-bit UID in hexadecimal
- Component name string

### Failure Scenarios

```mermaid
graph TB
    TESTS["Component Tests"]
    
    FAIL1["Static member mismatch"]
    FAIL2["Duplicate UID detected"]
    FAIL3["Move operation failure"]
    FAIL4["Allocation failure"]
    
    OUTPUT1["EXPECT_EQ failure<br/>Shows expected vs actual values"]
    OUTPUT2["EXPECT_NE failure<br/>Shows both conflicting device names"]
    OUTPUT3["Exception or crash<br/>During move operation"]
    OUTPUT4["EXPECT_TRUE failure<br/>Allocation returned nullptr"]
    
    TESTS --> FAIL1
    TESTS --> FAIL2
    TESTS --> FAIL3
    TESTS --> FAIL4
    
    FAIL1 --> OUTPUT1
    FAIL2 --> OUTPUT2
    FAIL3 --> OUTPUT3
    FAIL4 --> OUTPUT4
    
    style TESTS fill:#f9f9f9,stroke:#333,stroke-width:2px
```

**Failure Detection Patterns**: Different validation failures produce specific diagnostic output to aid debugging.

Example duplicate UID failure output:
```
test/unit_unified_test.cpp:66: Failure
Expected: (unit->identifier()) != (e->identifier()), actual: 0x12345678 vs 0x12345678
UnitNewSensor / UnitExistingSensor
```

**Sources:** [pio_project/test/unit_unified_test.cpp:56-80]()

---

## Integration with CI/CD

While the component validation test runs locally via PlatformIO, the CI/CD pipeline documented in [CI/CD Pipeline](#8.1) validates code quality before these tests execute. The test serves as a final check that:

1. **Builder macros** (see [Builder Macros](#10.4)) correctly generate static members
2. **Component constructors** properly initialize base classes
3. **UID generation** produces unique identifiers across the ecosystem
4. **Move semantics** work correctly for efficient component management

The test acts as a safeguard against breaking changes that would cause runtime failures when components are registered with `UnitUnified` (see [UnitUnified Manager](#3.2)).

**Sources:** [pio_project/test/unit_unified_test.cpp:1-169]()
