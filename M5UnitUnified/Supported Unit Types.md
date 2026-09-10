M5UnitUnified Supported Unit Types

# Supported Unit Types

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [README.ja.md](README.ja.md)
- [README.md](README.md)
- [pio_project/boards/m5stack-atoms3r.json](pio_project/boards/m5stack-atoms3r.json)
- [pio_project/boards/m5stack-nanoc6.json](pio_project/boards/m5stack-nanoc6.json)
- [pio_project/boards/m5stick-cplus2.json](pio_project/boards/m5stick-cplus2.json)
- [pio_project/platformio.ini](pio_project/platformio.ini)
- [pio_project/test/unit_unified_test.cpp](pio_project/test/unit_unified_test.cpp)
- [platformio.ini](platformio.ini)

</details>



This page provides a comprehensive catalog of the 40+ M5Stack unit types supported by M5UnitUnified, organized by functional category. Each unit type is implemented as a Component class that integrates with the unified API. For information about the component architecture that enables this support, see [Library Architecture](#1.1). For usage patterns with specific unit types, see [Usage Patterns](#5).

## Unit Categories

M5UnitUnified supports units across multiple functional domains. The following diagram shows the high-level categorization:

```mermaid
graph TB
    subgraph Units["M5UnitUnified Supported Units"]
        ENV["Environmental Sensors<br/>━━━━━━━━━━━━━<br/>10 units<br/>CO2, Temperature<br/>Humidity, Pressure"]
        
        METER["Measurement Units<br/>━━━━━━━━━━━━━<br/>8 units<br/>ADC, Current<br/>Voltage, Thermocouple"]
        
        SENSOR["Specialized Sensors<br/>━━━━━━━━━━━━━<br/>8 units<br/>Gesture, Heart Rate<br/>Distance, Color"]
        
        IO["I/O & Interface<br/>━━━━━━━━━━━━━<br/>9 units<br/>Hub, Weight<br/>DAC, GPIO Expansion"]
        
        INTERFACE["User Input<br/>━━━━━━━━━━━━━<br/>6 units<br/>RFID, Keyboard<br/>CardKB"]
        
        THERMO["Thermal<br/>━━━━━━━━━━━━━<br/>3 units<br/>IR Temperature"]
        
        CRYPTO["Security<br/>━━━━━━━━━━━━━<br/>2 units<br/>Crypto Authentication"]
    end
    
    Units --> I2C_PROTO["I2C Protocol<br/>Most units"]
    Units --> GPIO_PROTO["GPIO Protocol<br/>Pulse-based units"]
    Units --> UART_PROTO["UART Protocol<br/>RFID, Finger"]
    Units --> SPI_PROTO["SPI Protocol<br/>Future units"]
    
    I2C_PROTO --> COMPONENT["Component Base Class"]
    GPIO_PROTO --> COMPONENT
    UART_PROTO --> COMPONENT
    SPI_PROTO --> COMPONENT
```

Sources: [pio_project/test/unit_unified_test.cpp:86-164]()

## Environmental Sensors

Environmental sensors measure atmospheric conditions such as CO2, temperature, humidity, and pressure. All units in this category communicate via I2C.

| Unit Class | Default Address | Sensor IC | Measurements | Repository |
|------------|----------------|-----------|--------------|------------|
| `m5::unit::UnitSCD40` | 0x62 | SCD40 | CO2, Temperature, Humidity | M5Unit-ENV |
| `m5::unit::UnitSCD41` | 0x62 | SCD41 | CO2, Temperature, Humidity | M5Unit-ENV |
| `m5::unit::UnitSHT30` | 0x44 | SHT30 | Temperature, Humidity | M5Unit-ENV |
| `m5::unit::UnitQMP6988` | 0x70 | QMP6988 | Pressure, Temperature | M5Unit-ENV |
| `m5::unit::UnitENV3` | Multiple | SHT30 + QMP6988 | Temperature, Humidity, Pressure | M5Unit-ENV |
| `m5::unit::UnitBME688` | 0x76 | BME688 | Temperature, Humidity, Pressure, Gas | M5Unit-ENV |
| `m5::unit::UnitSGP30` | 0x58 | SGP30 | TVOC, eCO2 | M5Unit-ENV |
| `m5::unit::UnitSHT40` | 0x44 | SHT40 | Temperature, Humidity | M5Unit-ENV |
| `m5::unit::UnitBMP280` | 0x76 | BMP280 | Pressure, Temperature | M5Unit-ENV |
| `m5::unit::UnitENV4` | Multiple | SHT40 + BMP280 | Temperature, Humidity, Pressure | M5Unit-ENV |

Sources: [pio_project/test/unit_unified_test.cpp:87-97](), [pio_project/platformio.ini:21]()

## Measurement Units

Measurement units provide precision analog-to-digital conversion and electrical measurement capabilities.

| Unit Class | Default Address | Function | Resolution | Repository |
|------------|----------------|----------|------------|------------|
| `m5::unit::UnitADS1113` | 0x48 | 16-bit ADC | Single-ended | M5Unit-METER |
| `m5::unit::UnitADS1114` | 0x48 | 16-bit ADC | Single-ended | M5Unit-METER |
| `m5::unit::UnitADS1115` | 0x48 | 16-bit ADC | 4-channel differential | M5Unit-METER |
| `m5::unit::meter::UnitEEPROM` | 0x51 | EEPROM Storage | - | M5Unit-METER |
| `m5::unit::UnitAmeter` | 0x48 | Current Meter | 16-bit | M5Unit-METER |
| `m5::unit::UnitVmeter` | 0x49 | Voltage Meter | 16-bit | M5Unit-METER |
| `m5::unit::UnitKmeterISO` | 0x66 | Thermocouple K-Type | Isolated | M5Unit-METER |
| `m5::unit::UnitDualKmeter` | 0x66 | Dual Thermocouple | K-Type | M5Unit-METER |

Sources: [pio_project/test/unit_unified_test.cpp:99-107](), [pio_project/platformio.ini:22]()

## Hub and I/O Expansion

These units expand connectivity and GPIO capabilities.

| Unit Class | Default Address | Function | Channels | Repository |
|------------|----------------|----------|----------|------------|
| `m5::unit::UnitPCA9548AP` | 0x70 | I2C Hub | 8 channels | M5Unit-HUB |
| `m5::unit::UnitExtIO2` | 0x45 | GPIO Expansion | 8 I/O pins | M5Unit-EXTIO |

**Note:** The PaHub unit supports parent-child hierarchies, allowing multiple units to share the same I2C address space through channel switching. See [Parent-Child Hierarchies](#3.4) for details.

Sources: [pio_project/test/unit_unified_test.cpp:110](), [pio_project/test/unit_unified_test.cpp:146](), [pio_project/platformio.ini:23,31]()

## Gesture and Motion Sensors

| Unit Class | Default Address | Sensor IC | Capabilities | Repository |
|------------|----------------|-----------|--------------|------------|
| `m5::unit::UnitPAJ7620U2` | 0x73 | PAJ7620U2 | 9 gestures, proximity | M5Unit-GESTURE |

Sources: [pio_project/test/unit_unified_test.cpp:113](), [pio_project/platformio.ini:24]()

## Heart Rate and Oximetry

Photoplethysmography (PPG) sensors for heart rate and blood oxygen measurement.

| Unit Class | Default Address | Sensor IC | Measurements | Repository |
|------------|----------------|-----------|--------------|------------|
| `m5::unit::UnitMAX30100` | 0x57 | MAX30100 | Heart Rate | M5Unit-HEART |
| `m5::unit::UnitMAX30102` | 0x57 | MAX30102 | Heart Rate, SpO2 | M5Unit-HEART |

Sources: [pio_project/test/unit_unified_test.cpp:116-117](), [pio_project/platformio.ini:25]()

## Time-of-Flight Distance Sensors

Laser-based distance measurement units using different sensor generations.

| Unit Class | Default Address | Sensor IC | Range | Repository |
|------------|----------------|-----------|-------|------------|
| `m5::unit::UnitVL53L0X` | 0x29 | VL53L0X | Short range | M5Unit-TOF |
| `m5::unit::UnitVL53L1X` | 0x29 | VL53L1X | Medium range | M5Unit-TOF |

Sources: [pio_project/test/unit_unified_test.cpp:120-121](), [pio_project/platformio.ini:26]()

## Weight Sensors

Load cell interface units using HX711 ADC.

| Unit Class | Default Address | Function | Protocol | Repository |
|------------|----------------|----------|----------|------------|
| `m5::unit::UnitWeightI2C` | 0x26 | Weight Scale | I2C | M5Unit-WEIGHT |
| `m5::unit::UnitMiniScales` | 0x26 | Mini Weight Scale | I2C | M5Unit-WEIGHT |

Sources: [pio_project/test/unit_unified_test.cpp:124-125](), [pio_project/platformio.ini:27]()

## Analog and Digital Conversion

DAC and additional ADC units for signal generation and conversion.

| Unit Class | Default Address | Function | Channels | Resolution | Repository |
|------------|----------------|----------|----------|------------|------------|
| `m5::unit::UnitMCP4725` | 0x60 | DAC | 1 | 12-bit | M5Unit-ANADIG |
| `m5::unit::UnitGP8413` | 0x59 | DAC | 2 | 15-bit | M5Unit-ANADIG |
| `m5::unit::UnitADS11XX` | 0x48 | ADC Base | - | 16-bit | M5Unit-ANADIG |
| `m5::unit::UnitADS1110` | 0x48 | ADC | 1 | 16-bit | M5Unit-ANADIG |
| `m5::unit::UnitADS1100` | 0x48 | ADC | 1 | 16-bit | M5Unit-ANADIG |

Sources: [pio_project/test/unit_unified_test.cpp:128-132](), [pio_project/platformio.ini:28]()

## Color Sensors

RGB color detection and ambient light sensing.

| Unit Class | Default Address | Sensor IC | Function | Repository |
|------------|----------------|-----------|----------|------------|
| `m5::unit::UnitTCS34725` | 0x29 | TCS34725 | RGB + Clear, Lux | M5Unit-COLOR |

Sources: [pio_project/test/unit_unified_test.cpp:135](), [pio_project/platformio.ini:29]()

## Thermal/IR Temperature Sensors

Non-contact infrared temperature measurement units.

| Unit Class | Default Address | Sensor IC | FOV | Temperature Range | Repository |
|------------|----------------|-----------|-----|-------------------|------------|
| `m5::unit::UnitMLX90614` | 0x5A | MLX90614 | Standard | -70°C to 380°C | M5Unit-THERMO |
| `m5::unit::UnitMLX90614BAA` | 0x5A | MLX90614BAA | Wide | -70°C to 380°C | M5Unit-THERMO |
| `m5::unit::UnitNCIR2` | 0x5A | MLX90614ESF | Standard | -70°C to 380°C | M5Unit-THERMO |

Sources: [pio_project/test/unit_unified_test.cpp:138-140](), [pio_project/platformio.ini:30]()

## Ultrasonic Distance

Ultrasonic ranging sensor for distance measurement.

| Unit Class | Default Address | Function | Protocol | Repository |
|------------|----------------|----------|----------|------------|
| `m5::unit::UnitRCWL9620` | 0x57 | Ultrasonic Range | I2C | M5Unit-DISTANCE |

Sources: [pio_project/test/unit_unified_test.cpp:143](), [pio_project/platformio.ini:35]()

## Infrared Presence Detection

Advanced IR presence and motion detection.

| Unit Class | Default Address | Sensor IC | Function | Repository |
|------------|----------------|-----------|----------|------------|
| `m5::unit::UnitSTHS34PF80` | 0x5A | STHS34PF80 | Presence Detection | M5Unit-INFRARED |

Sources: [pio_project/test/unit_unified_test.cpp:149](), [pio_project/platformio.ini:32]()

## Cryptographic Authentication

Secure element units for authentication and encryption.

| Unit Class | Default Address | Chip | Function | Repository |
|------------|----------------|------|----------|------------|
| `m5::unit::UnitATECC608B` | 0x60 | ATECC608B | Crypto Authentication | M5Unit-CRYPTO |
| `m5::unit::UnitATECC608B_TNGTLS` | 0x6A | ATECC608B | TLS Authentication | M5Unit-CRYPTO |

Sources: [pio_project/test/unit_unified_test.cpp:152-153](), [pio_project/platformio.ini:33]()

## RFID Readers

RFID/NFC reader units supporting various card protocols.

| Unit Class | Default Address | Chip | Protocol | Frequency | Repository |
|------------|----------------|------|----------|-----------|------------|
| `m5::unit::UnitMFRC522` | 0x28 | MFRC522 | UART | 13.56 MHz | M5Unit-RFID |
| `m5::unit::UnitWS1850S` | 0x28 | WS1850S | UART | 13.56 MHz | M5Unit-RFID |

**Note:** RFID units use UART communication rather than I2C.

Sources: [pio_project/test/unit_unified_test.cpp:156-157](), [pio_project/platformio.ini:34]()

## Keyboard and Input Devices

Human interface devices for text and command input.

| Unit Class | Default Address | Function | Keys | Protocol | Repository |
|------------|----------------|----------|------|----------|------------|
| `m5::unit::UnitKeyboard` | 0x5F | Full Keyboard | Full layout | I2C | M5Unit-KEYBOARD |
| `m5::unit::UnitKeyboardBitwise` | 0x5F | Keyboard (bitwise) | Full layout | I2C | M5Unit-KEYBOARD |
| `m5::unit::UnitCardKB` | 0x5F | Card Keyboard | Compact | I2C | M5Unit-KEYBOARD |
| `m5::unit::UnitFacesQWERTY` | 0x08 | FACES Keyboard | QWERTY | I2C | M5Unit-KEYBOARD |

Sources: [pio_project/test/unit_unified_test.cpp:160-163](), [pio_project/platformio.ini:36]()

## Communication Protocol Distribution

The following diagram shows how units are distributed across communication protocols:

```mermaid
graph LR
    subgraph Protocols["Communication Protocols"]
        I2C["I2C Protocol<br/>━━━━━━━━━━━━━<br/>AdapterI2C<br/>TwoWire or M5HAL Bus"]
        GPIO["GPIO Protocol<br/>━━━━━━━━━━━━━<br/>AdapterGPIO<br/>RMT v1/v2 Support"]
        UART["UART Protocol<br/>━━━━━━━━━━━━━<br/>AdapterUART<br/>HardwareSerial"]
        SPI["SPI Protocol<br/>━━━━━━━━━━━━━<br/>AdapterSPI<br/>SPIClass"]
    end
    
    I2C --> ENV_UNITS["Environmental: 10 units"]
    I2C --> METER_UNITS["Measurement: 8 units"]
    I2C --> SENSOR_UNITS["Sensors: 8 units"]
    I2C --> IO_UNITS["I/O & Hub: 2 units"]
    I2C --> ANADIG_UNITS["DAC/ADC: 5 units"]
    I2C --> THERMO_UNITS["Thermal: 3 units"]
    I2C --> CRYPTO_UNITS["Crypto: 2 units"]
    I2C --> INPUT_UNITS["Input: 4 units"]
    
    UART --> RFID_UNITS["RFID: 2 units"]
    
    GPIO --> PRESSURE_UNITS["Pressure Tube<br/>Future GPIO units"]
    
    SPI --> FUTURE["Future SPI units"]
    
    style ENV_UNITS fill:#f9f9f9
    style METER_UNITS fill:#f9f9f9
    style SENSOR_UNITS fill:#f9f9f9
    style IO_UNITS fill:#f9f9f9
    style ANADIG_UNITS fill:#f9f9f9
    style THERMO_UNITS fill:#f9f9f9
    style CRYPTO_UNITS fill:#f9f9f9
    style INPUT_UNITS fill:#f9f9f9
    style RFID_UNITS fill:#f9f9f9
    style PRESSURE_UNITS fill:#f9f9f9
    style FUTURE fill:#f9f9f9
```

Sources: [pio_project/test/unit_unified_test.cpp:15-28](), [README.md:226-231]()

## Unit Properties and Identification

Each unit component exposes standard properties for identification and configuration:

```mermaid
graph TB
    CLASS["Unit Class Definition<br/>e.g. m5::unit::UnitSCD40"]
    
    CLASS --> STATIC_PROPS["Static Properties"]
    CLASS --> INSTANCE_PROPS["Instance Properties"]
    
    STATIC_PROPS --> DEFAULT_ADDR["DEFAULT_ADDRESS<br/>uint8_t<br/>I2C address"]
    STATIC_PROPS --> UID["uid<br/>uint32_t<br/>Unique identifier"]
    STATIC_PROPS --> NAME["name<br/>const char*<br/>Device name"]
    STATIC_PROPS --> ATTR["attr<br/>attribute_t<br/>Attributes flags"]
    
    INSTANCE_PROPS --> ADDRESS["address()<br/>Returns I2C address"]
    INSTANCE_PROPS --> DEVICE_NAME["deviceName()<br/>Returns name string"]
    INSTANCE_PROPS --> IDENTIFIER["identifier()<br/>Returns unique ID"]
    INSTANCE_PROPS --> ATTRIBUTE["attribute()<br/>Returns attributes"]
    
    TEST["Unit Test Validation<br/>unit_unified_test.cpp"]
    
    TEST -.validates.-> DEFAULT_ADDR
    TEST -.validates.-> UID
    TEST -.validates.-> NAME
    TEST -.validates no duplicates.-> UID
```

The test suite validates that each unit has:
- Consistent values between static class properties and instance methods
- Unique identifier (`uid`) across all unit types
- Valid default I2C address (for I2C units)
- Properly set attribute flags

Sources: [pio_project/test/unit_unified_test.cpp:48-80]()

## Library Dependencies

Each unit type is distributed as a separate Arduino library that depends on M5UnitUnified. The dependency structure enables users to install only the units they need:

| Library Name | Contains Unit Types | PlatformIO Package |
|--------------|--------------------|--------------------|
| M5Unit-ENV | Environmental sensors (10 units) | `m5stack/M5Unit-ENV` |
| M5Unit-METER | Measurement units (8 units) | `m5stack/M5Unit-METER` |
| M5Unit-HUB | I2C hub units (1 unit) | `m5stack/M5Unit-HUB` |
| M5Unit-GESTURE | Gesture sensor (1 unit) | `m5stack/M5Unit-GESTURE` |
| M5Unit-HEART | Heart rate sensors (2 units) | `m5stack/M5Unit-HEART` |
| M5Unit-TOF | Time-of-flight sensors (2 units) | `m5stack/M5Unit-TOF` |
| M5Unit-WEIGHT | Weight sensors (2 units) | `m5stack/M5Unit-WEIGHT` |
| M5Unit-ANADIG | DAC/ADC units (5 units) | `m5stack/M5Unit-ANADIG` |
| M5Unit-COLOR | Color sensor (1 unit) | `m5stack/M5Unit-COLOR` |
| M5Unit-THERMO | IR temperature sensors (3 units) | `m5stack/M5Unit-THERMO` |
| M5Unit-DISTANCE | Ultrasonic sensor (1 unit) | `m5stack/M5Unit-DISTANCE` |
| M5Unit-EXTIO | GPIO expansion (1 unit) | `m5stack/M5Unit-EXTIO` |
| M5Unit-INFRARED | IR presence sensor (1 unit) | `m5stack/M5Unit-INFRARED` |
| M5Unit-CRYPTO | Crypto chips (2 units) | `m5stack/M5Unit-CRYPTO` |
| M5Unit-RFID | RFID readers (2 units) | `m5stack/M5Unit-RFID` |
| M5Unit-KEYBOARD | Input devices (4 units) | `m5stack/M5Unit-KEYBOARD` |

All unit libraries depend on:
- `M5UnitUnified` (this library - provides Component base class)
- `M5Unified` (device initialization, pin mapping)
- `M5Utility` (common utilities)

Sources: [pio_project/platformio.ini:18-36](), [platformio.ini:13-15](), [README.md:26-39]()

## Future Expansion

The adapter pattern enables straightforward addition of new unit types and communication protocols. Current protocol support:
- **I2C**: Fully supported via `AdapterI2C` with dual backend (Arduino Wire, M5HAL Bus)
- **GPIO**: Supported via `AdapterGPIO` with RMT v1/v2 for pulse timing
- **UART**: Supported via `AdapterUART` with HardwareSerial
- **SPI**: Framework exists via `AdapterSPI` with SPIClass

For adding new units, see [Contributing](#8.3).

Sources: [README.md:221-231]()
