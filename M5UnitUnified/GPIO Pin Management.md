M5UnitUnified GPIO Pin Management

# GPIO Pin Management

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [src/m5_unit_component/adapter.cpp](src/m5_unit_component/adapter.cpp)
- [src/m5_unit_component/adapter_gpio.cpp](src/m5_unit_component/adapter_gpio.cpp)
- [src/m5_unit_component/adapter_gpio.hpp](src/m5_unit_component/adapter_gpio.hpp)
- [src/m5_unit_component/adapter_gpio_v1.cpp](src/m5_unit_component/adapter_gpio_v1.cpp)
- [src/m5_unit_component/adapter_gpio_v2.cpp](src/m5_unit_component/adapter_gpio_v2.cpp)
- [src/m5_unit_component/adapter_gpio_v2.hpp](src/m5_unit_component/adapter_gpio_v2.hpp)
- [src/m5_unit_component/identify_functions.hpp](src/m5_unit_component/identify_functions.hpp)
- [src/m5_unit_component/pin.cpp](src/m5_unit_component/pin.cpp)
- [src/m5_unit_component/pin.hpp](src/m5_unit_component/pin.hpp)

</details>



This document describes the GPIO pin state management system in M5UnitUnified, specifically the `pin_backup_t` class and its role in saving and restoring GPIO pin configurations. This system enables adapters to temporarily reconfigure pins for unit communication while preserving the original pin state for later restoration. For information about GPIO communication protocols and RMT functionality, see [GPIO and RMT](#4.2).

## Overview

The GPIO pin management system provides low-level pin configuration backup and restore capabilities. The library currently accesses GPIO registers directly via ESP-IDF APIs but is designed for future migration to M5HAL for unified hardware abstraction.

**Key Capabilities:**
- Save complete GPIO pin configuration state
- Restore pin configuration to previous state
- Support for multiple ESP32 variants (excluding ESP32-P4)
- Direct register-level access for precise state preservation

Sources: [src/m5_unit_component/pin.hpp:1-47](), [src/m5_unit_component/pin.cpp:1-107]()

## The pin_backup_t Class

The `pin_backup_t` class encapsulates all state necessary to save and restore a GPIO pin's configuration. It captures both the peripheral routing and the pin's electrical characteristics.

### Class Structure

```mermaid
classDiagram
    class pin_backup_t {
        -uint32_t _io_mux_gpio_reg
        -uint32_t _gpio_pin_reg
        -uint32_t _gpio_func_out_reg
        -uint32_t _gpio_func_in_reg
        -int16_t _in_func_num
        -int8_t _pin_num
        -bool _gpio_enable
        +pin_backup_t(int pin_num)
        +setPin(int pin_num)
        +getPin() int8_t
        +backup() void
        +restore() void
    }
```

**Captured State:**
| Member | Purpose | Register Source |
|--------|---------|-----------------|
| `_io_mux_gpio_reg` | IO MUX configuration | `GPIO_PIN_MUX_REG[pin_num]` |
| `_gpio_pin_reg` | Pin control register | `GPIO_PIN0_REG + (pin_num * 4)` |
| `_gpio_func_out_reg` | Output function routing | `GPIO_FUNC0_OUT_SEL_CFG_REG + (pin_num * 4)` |
| `_gpio_func_in_reg` | Input function routing | `GPIO_FUNC0_IN_SEL_CFG_REG + (func_num * 4)` |
| `_in_func_num` | Input function number | Extracted from `_gpio_func_out_reg` |
| `_gpio_enable` | Output enable bit | `GPIO_ENABLE_REG` or `GPIO_ENABLE1_REG` |

Sources: [src/m5_unit_component/pin.hpp:19-43](), [src/m5_unit_component/pin.cpp:22-27]()

## Backup Process

The backup process captures the complete GPIO configuration by reading ESP-IDF hardware registers. The operation is performed in the constructor if a valid pin number is provided, or can be triggered manually via `backup()`.

### Backup Workflow

```mermaid
flowchart TD
    Start["pin_backup_t(pin_num)"] --> ValidCheck{"pin_num >= 0 &&<br/>pin_num < GPIO_NUM_MAX?"}
    ValidCheck -->|No| Skip["Skip backup<br/>(invalid pin)"]
    ValidCheck -->|Yes| SaveMux["Save IO_MUX_GPIO_REG<br/>Pin multiplexing config"]
    SaveMux --> SavePin["Save GPIO_PIN_REG<br/>Pin control bits"]
    SavePin --> SaveFuncOut["Save GPIO_FUNC_OUT_SEL_CFG<br/>Output function routing"]
    SaveFuncOut --> ExtractFunc["Extract func_num from<br/>GPIO_FUNC_OUT_SEL"]
    ExtractFunc --> ValidFunc{"func_num valid?"}
    ValidFunc -->|Yes| SaveFuncIn["Save GPIO_FUNC_IN_SEL_CFG<br/>Input function routing"]
    SaveFuncIn --> VerifyFunc{"func_num matches<br/>stored value?"}
    VerifyFunc -->|Yes| StoreFuncNum["Store _in_func_num"]
    VerifyFunc -->|No| InvalidFunc["_in_func_num = -1"]
    ValidFunc -->|No| InvalidFunc
    StoreFuncNum --> SaveEnable["Save GPIO_ENABLE bit<br/>from GPIO_ENABLE_REG"]
    InvalidFunc --> SaveEnable
    SaveEnable --> Done["Backup complete"]
    Skip --> Done
```

### Register Access Implementation

The backup process directly accesses hardware registers using reinterpret_cast for memory-mapped I/O:

```
IO_MUX_GPIO_REG[pin]:     _io_mux_gpio_reg = *reinterpret_cast<uint32_t*>(GPIO_PIN_MUX_REG[pin_num])
GPIO_PIN_REG:             _gpio_pin_reg = *(GPIO_PIN0_REG + (pin_num * 4))
GPIO_FUNC_OUT_SEL_CFG:    _gpio_func_out_reg = *(GPIO_FUNC0_OUT_SEL_CFG_REG + (pin_num * 4))
GPIO_FUNC_IN_SEL_CFG:     _gpio_func_in_reg = *(GPIO_FUNC0_IN_SEL_CFG_REG + (func_num * 4))
GPIO_ENABLE:              Read from GPIO_ENABLE_REG or GPIO_ENABLE1_REG (for pins >= 32)
```

Sources: [src/m5_unit_component/pin.cpp:29-59]()

## Restore Process

The restore process reverses the backup by writing saved values back to the hardware registers. This operation precisely reconstructs the pin's previous configuration, including peripheral routing and electrical characteristics.

### Restore Workflow

```mermaid
flowchart TD
    Start["restore()"] --> ValidCheck{"pin_num >= 0 &&<br/>pin_num < GPIO_NUM_MAX?"}
    ValidCheck -->|No| Skip["Skip restore<br/>(invalid pin)"]
    ValidCheck -->|Yes| CheckFuncNum{"_in_func_num valid<br/>(&lt; 256)?"}
    CheckFuncNum -->|Yes| RestoreFuncIn["Restore GPIO.func_in_sel_cfg<br/>Input function routing"]
    RestoreFuncIn --> RestoreMux
    CheckFuncNum -->|No| RestoreMux["Restore IO_MUX_GPIO_REG<br/>Pin multiplexing"]
    RestoreMux --> RestorePin["Restore GPIO_PIN_REG<br/>Pin control"]
    RestorePin --> RestoreFuncOut["Restore GPIO_FUNC_OUT_SEL_CFG<br/>Output function"]
    RestoreFuncOut --> GetEnableReg["Select GPIO_ENABLE_REG<br/>or GPIO_ENABLE1_REG"]
    GetEnableReg --> ReadCurrent["Read current enable value"]
    ReadCurrent --> UpdateBit{"_gpio_enable?"}
    UpdateBit -->|Yes| SetBit["Set pin bit<br/>val |= pin_mask"]
    UpdateBit -->|No| ClearBit["Clear pin bit<br/>val &= ~pin_mask"]
    SetBit --> WriteBack["Write to GPIO_ENABLE_REG"]
    ClearBit --> WriteBack
    WriteBack --> Done["Restore complete"]
    Skip --> Done
```

Sources: [src/m5_unit_component/pin.cpp:61-102]()

## GPIO Configuration Modes

The GPIO adapter system uses predefined mode configurations stored in `gpio_cfg_table`. Each mode specifies the complete `gpio_config_t` structure for different pin operation types.

### Available GPIO Modes

```mermaid
graph LR
    subgraph "Digital Modes"
        Input["Input<br/>GPIO_MODE_INPUT"]
        Output["Output<br/>GPIO_MODE_OUTPUT"]
        InputPullup["InputPullup<br/>GPIO_MODE_INPUT<br/>+PULLUP"]
        InputPulldown["InputPulldown<br/>GPIO_MODE_INPUT<br/>+PULLDOWN"]
    end
    
    subgraph "Special Modes"
        OpenDrain["OpenDrain<br/>GPIO_MODE_OUTPUT_OD<br/>+PULLUP"]
        OutputOpenDrain["OutputOpenDrain<br/>GPIO_MODE_OUTPUT_OD"]
        Analog["Analog<br/>GPIO_MODE_DISABLE"]
    end
    
    subgraph "RMT Modes"
        RmtRX["RmtRX<br/>(via RMT driver)"]
        RmtTX["RmtTX<br/>(via RMT driver)"]
        RmtRXTX["RmtRXTX<br/>(bidirectional)"]
    end
```

### Mode Configuration Table

| Mode Index | GPIO Mode | Pull Up | Pull Down | Intr Type | Usage |
|------------|-----------|---------|-----------|-----------|-------|
| 0 | `GPIO_MODE_INPUT` | Disabled | Disabled | Disabled | Basic input |
| 1 | `GPIO_MODE_OUTPUT` | Disabled | Disabled | Disabled | Basic output |
| 2 | `GPIO_MODE_INPUT` | Enabled | Disabled | Disabled | Pullup mode |
| 3 | `GPIO_MODE_INPUT` | Enabled | Disabled | Disabled | Input with pullup |
| 4 | `GPIO_MODE_INPUT` | Disabled | Enabled | Disabled | Pulldown mode |
| 5 | `GPIO_MODE_INPUT` | Disabled | Enabled | Disabled | Input with pulldown |
| 6 | `GPIO_MODE_OUTPUT_OD` | Enabled | Disabled | Disabled | Open drain with pullup |
| 7 | `GPIO_MODE_OUTPUT_OD` | Disabled | Disabled | Disabled | Open drain output |
| 8 | `GPIO_MODE_DISABLE` | Disabled | Disabled | Disabled | Analog/disabled |

Sources: [src/m5_unit_component/adapter_gpio.cpp:45-145]()

## GPIO to ADC Channel Mapping

The library maintains platform-specific lookup tables (`gpio_to_adc_table`) that map GPIO pin numbers to ADC channels. This enables analog input functionality via `read_analog()`.

### ADC Mapping by Platform

```mermaid
graph TB
    GPIO["GPIO Pin Number"] --> Lookup["gpio_to_adc_table"]
    Lookup --> Check{"Pin in range?"}
    Check -->|No| Invalid["-1<br/>(Invalid)"]
    Check -->|Yes| Extract["Extract ADC channel<br/>(0-9: ADC1, 10+: ADC2)"]
    
    Extract --> ESP32["ESP32<br/>GPIO 32-39: ADC1<br/>GPIO 0,2,4,12-15,25-27: ADC2"]
    Extract --> ESP32S3["ESP32-S3/S2<br/>GPIO 1-10: ADC1<br/>GPIO 11-20: ADC2"]
    Extract --> ESP32C3["ESP32-C3/C2<br/>GPIO 0-4: ADC1<br/>GPIO 5: ADC2"]
    Extract --> ESP32C6["ESP32-C6/H2<br/>GPIO 0-6: ADC1"]
    Extract --> ESP32P4["ESP32-P4<br/>GPIO 16-23: ADC1<br/>GPIO 49-54: ADC2"]
```

**Channel Encoding:**
- Values 0-9: ADC1 channels 0-9
- Values 10+: ADC2 channels (value - 10)
- Value -1: Pin does not support ADC

The `gpio_to_adc_channel()` helper function normalizes these values to channel numbers:
```cpp
// Returns channel number 0-9 for both ADC1 and ADC2
int8_t gpio_to_adc_channel(const int8_t pin)
{
    auto v = gpio_to_adc_table[pin];
    return (v < 10) ? v : v - 10;  // Normalize ADC2 values
}
```

Sources: [src/m5_unit_component/adapter_gpio.cpp:147-315]()

## Platform-Specific Considerations

### ESP32-P4 Limitations

The ESP32-P4 platform is currently **not supported** for pin backup/restore operations. All backup and restore logic is disabled via conditional compilation:

```cpp
#if !defined(CONFIG_IDF_TARGET_ESP32P4)
    // Backup/restore implementation
#else
    #pragma message "ESP32P4 was not support"
#endif
```

This limitation exists because ESP32-P4 has a different GPIO register architecture that requires specialized handling not yet implemented in the library.

Sources: [src/m5_unit_component/pin.cpp:31-58](), [src/m5_unit_component/pin.cpp:63-101]()

### ESP-IDF Version Detection

The library uses preprocessor detection to select appropriate GPIO and peripheral APIs based on the ESP-IDF version:

```mermaid
flowchart LR
    Check["ESP_IDF_VERSION"] --> V4_Check{"< 5.0.0?"}
    V4_Check -->|Yes| V4["RMT v1 API<br/>ADC v1 API<br/>driver/adc.h"]
    V4_Check -->|No| V5["RMT v2 API<br/>ADC Oneshot API<br/>esp_adc/adc_oneshot.h"]
    
    V4 --> Define4["M5_UNIT_UNIFIED_USING_RMT_V2<br/>(undefined)"]
    V5 --> Define5["M5_UNIT_UNIFIED_USING_RMT_V2<br/>M5_UNIT_UNIFIED_USING_ADC_ONESHOT<br/>(defined)"]
```

Sources: [src/m5_unit_component/identify_functions.hpp:13-27](), [src/m5_unit_component/adapter_gpio.cpp:14-20]()

## Integration with Adapter System

The pin management system is designed as infrastructure for adapter implementations but is currently not actively used in the codebase. It provides a foundation for future features requiring temporary pin reconfiguration.

### Relationship to GPIO Adapters

```mermaid
graph TB
    subgraph "Future Usage Pattern"
        Component["Component"] --> Adapter["AdapterGPIO"]
        Adapter --> Backup["pin_backup_t::backup()<br/>(before reconfiguration)"]
        Backup --> Configure["Configure pin for<br/>unit communication"]
        Configure --> Communicate["RMT/Digital/Analog<br/>operations"]
        Communicate --> Restore["pin_backup_t::restore()<br/>(after communication)"]
    end
    
    subgraph "Current GPIO Adapter Operations"
        AdapterGPIO["AdapterGPIO"] --> PinMode["pin_mode()<br/>Direct gpio_config()"]
        AdapterGPIO --> Digital["write_digital()<br/>read_digital()"]
        AdapterGPIO --> Analog["write_analog()<br/>read_analog()"]
        AdapterGPIO --> RMT["writeWithTransaction()<br/>readWithTransaction()"]
    end
    
    Backup -.not yet used.-> PinMode
```

**Current Status:**
- `pin_backup_t` is implemented but not instantiated in adapter code
- GPIO operations use `gpio_config()` directly without backup
- Future enhancement could add automatic backup/restore for pin mode changes

Sources: [src/m5_unit_component/pin.hpp:1-47](), [src/m5_unit_component/adapter_gpio.cpp:349-358]()

## GPIO Operations Implementation

The `GPIOImpl` base class provides the fundamental GPIO operations used by both RMT v1 and v2 adapters.

### Core GPIO Methods

```mermaid
classDiagram
    class GPIOImpl {
        +pin_mode(gpio_num_t, Mode) error_t
        +write_digital(gpio_num_t, bool) error_t
        +read_digital(gpio_num_t, bool&) error_t
        +write_analog(gpio_num_t, uint16_t) error_t
        +read_analog(uint16_t&, gpio_num_t) error_t
        +pulse_in(uint32_t&, gpio_num_t, int, uint32_t) error_t
    }
    
    class AdapterGPIOBase {
        +pinModeRX(Mode) error_t
        +writeDigitalRX(bool) error_t
        +readDigitalRX(bool&) error_t
        +writeAnalogRX(uint16_t) error_t
        +readAnalogRX(uint16_t&) error_t
        +pulseInRX(uint32_t&, int, uint32_t) error_t
        +pinModeTX(Mode) error_t
        +writeDigitalTX(bool) error_t
        +readDigitalTX(bool&) error_t
        +writeAnalogTX(uint16_t) error_t
        +readAnalogTX(uint16_t&) error_t
        +pulseInTX(uint32_t&, int, uint32_t) error_t
    }
    
    GPIOImpl <-- AdapterGPIOBase : uses
```

### Pin Mode Configuration

The `pin_mode()` implementation applies a configuration from `gpio_cfg_table` and calls `gpio_config()`:

```
1. Validate mode < gpio::Mode::RmtRX (modes 0-8 are direct GPIO modes)
2. Copy configuration from gpio_cfg_table[mode]
3. Set pin_bit_mask = 1ULL << pin
4. Call gpio_config(&cfg)
5. Return OK or INVALID_ARGUMENT
```

**RMT Modes** (`gpio::Mode::RmtRX`, `RmtTX`, `RmtRXTX`) are handled separately by RMT-specific adapter implementations in `GPIOImplV1` or `GPIOImplV2`.

Sources: [src/m5_unit_component/adapter_gpio.cpp:349-358](), [src/m5_unit_component/adapter_gpio.hpp:43-158]()

### Pulse Measurement

The `pulse_in()` method measures pulse duration using ESP32 microsecond timer (`esp_timer_get_time()`):

```
Algorithm:
1. Wait for previous pulse to end (while pin == state)
2. Wait for pulse to start (while pin != state)
3. Record pulse_start timestamp
4. Wait for pulse to end (while pin == state)
5. Calculate duration = pulse_end - pulse_start
6. Return TIMEOUT_ERROR if any phase exceeds timeout_us
```

This polling-based implementation provides microsecond resolution but is blocking and CPU-intensive for long pulses.

Sources: [src/m5_unit_component/adapter_gpio.cpp:463-499]()

## Future M5HAL Migration

The current implementation directly accesses ESP-IDF APIs and hardware registers. Comments throughout the code indicate planned migration to M5HAL for unified hardware abstraction:

```cpp
/*!
  @file adapter_gpio.cpp
  @brief Adapters to treat M5HAL and RMT in the same way
  @note  Currently handles GPIO directly, but will handle via M5HAL in the future
*/
```

```cpp
/*!
  @file pin.hpp
  @brief PIN settings save/restore
  @todo Will be transferred to M5HAL in the future
*/
```

### Migration Benefits

**Expected improvements:**
- **Unified API:** Single interface across all M5Stack devices
- **Abstraction:** Hide platform-specific register differences
- **Maintainability:** Centralized hardware access logic
- **Extensibility:** Easier support for new ESP32 variants (e.g., ESP32-P4)
- **Testing:** Mockable hardware layer for unit tests

The `pin_backup_t` class structure is designed to facilitate this migration by encapsulating all state manipulation in a single class that can be reimplemented using M5HAL primitives.

Sources: [src/m5_unit_component/adapter_gpio.cpp:1-11](), [src/m5_unit_component/pin.hpp:1-10]()
