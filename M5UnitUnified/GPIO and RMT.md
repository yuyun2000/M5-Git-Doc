M5UnitUnified GPIO and RMT

# GPIO and RMT

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [src/m5_unit_component/adapter_gpio.cpp](src/m5_unit_component/adapter_gpio.cpp)
- [src/m5_unit_component/adapter_gpio.hpp](src/m5_unit_component/adapter_gpio.hpp)
- [src/m5_unit_component/adapter_gpio_v1.cpp](src/m5_unit_component/adapter_gpio_v1.cpp)
- [src/m5_unit_component/adapter_gpio_v2.cpp](src/m5_unit_component/adapter_gpio_v2.cpp)
- [src/m5_unit_component/adapter_gpio_v2.hpp](src/m5_unit_component/adapter_gpio_v2.hpp)
- [src/m5_unit_component/identify_functions.hpp](src/m5_unit_component/identify_functions.hpp)

</details>



## Purpose and Scope

This page documents the GPIO and RMT (Remote Control Transceiver) communication adapter in M5UnitUnified. The `AdapterGPIO` class provides a unified interface for GPIO operations and RMT-based pulse communication, supporting both ESP-IDF RMT v1 (ESP-IDF 4.x) and RMT v2 (ESP-IDF 5.x+) APIs through conditional compilation.

**Scope of this document:**
- `AdapterGPIOBase` and `AdapterGPIO` class architecture
- Digital and analog I/O operations
- Pulse measurement (`pulseIn` functionality)
- RMT v1 and v2 implementation differences
- Configuration structures and channel management

For the general adapter pattern and Pimpl design, see [Adapter Pattern](#3.3). For ESP-IDF version detection mechanisms, see [ESP-IDF Version Handling](#10.2).

**Sources:** [src/m5_unit_component/adapter_gpio.hpp:1-164](), [src/m5_unit_component/adapter_gpio.cpp:1-507]()

---

## Class Architecture

The GPIO adapter follows the Pimpl pattern with version-specific implementations selected at compile time.

### Class Hierarchy Diagram

```mermaid
classDiagram
    class Adapter {
        <<abstract>>
        +Type type()
        +Impl* impl()
    }
    
    class AdapterGPIOBase {
        +GPIOImpl* impl()
        +gpio_num_t rx_pin()
        +gpio_num_t tx_pin()
        +bool begin(adapter_config_t)
    }
    
    class GPIOImpl {
        <<abstract>>
        #gpio_num_t _rx_pin
        #gpio_num_t _tx_pin
        #adapter_config_t _adapter_cfg
        +gpio_num_t rx_pin()
        +gpio_num_t tx_pin()
        +begin(adapter_config_t)
        +pinModeRX(Mode)
        +writeDigitalRX(bool)
        +readDigitalRX(bool&)
        +writeAnalogRX(uint16_t)
        +readAnalogRX(uint16_t&)
        +pulseInRX(uint32_t&, int, uint32_t)
        +pinModeTX(Mode)
        +writeDigitalTX(bool)
        +readDigitalTX(bool&)
        +writeAnalogTX(uint16_t)
        +readAnalogTX(uint16_t&)
        +pulseInTX(uint32_t&, int, uint32_t)
        #pin_mode(gpio_num_t, Mode)
        #write_digital(gpio_num_t, bool)
        #read_digital(gpio_num_t, bool&)
        #write_analog(gpio_num_t, uint16_t)
        #read_analog(uint16_t&, gpio_num_t)
        #pulse_in(uint32_t&, gpio_num_t, int, uint32_t)
    }
    
    class GPIOImplV1 {
        -rmt_config_t _rx_config
        -rmt_config_t _tx_config
        +begin(adapter_config_t)
        +writeWithTransaction(uint8_t*, size_t, uint32_t)
        +readWithTransaction(uint8_t*, size_t)
    }
    
    class GPIOImplV2 {
        -rmt_channel_handle_t _rx_handle
        -rmt_channel_handle_t _tx_handle
        -rmt_rx_channel_config_t _rx_config
        -rmt_tx_channel_config_t _tx_config
        -uint8_t* _rx_buf
        -SemaphoreHandle_t _sem
        -static QueueHandle_t _receive_queue
        -static TaskHandle_t _receive_task_handle
        +begin(adapter_config_t)
        +writeWithTransaction(uint8_t*, size_t, uint32_t)
        +readWithTransaction(uint8_t*, size_t)
        +callbackReceive(...)
        -createReceiveTask()
        -receive_loop_task(void*)
        -receive_loop(uint16_t)
    }
    
    class AdapterGPIO {
        +AdapterGPIO(int8_t rx_pin, int8_t tx_pin)
    }

    Adapter <|-- AdapterGPIOBase
    AdapterGPIOBase <|-- AdapterGPIO
    Adapter.Impl <|-- GPIOImpl
    GPIOImpl <|-- GPIOImplV1
    GPIOImpl <|-- GPIOImplV2
    AdapterGPIOBase o-- GPIOImpl
    AdapterGPIO ..> GPIOImplV1 : "creates (RMT v1)"
    AdapterGPIO ..> GPIOImplV2 : "creates (RMT v2)"
```

The `AdapterGPIO` constructor instantiates either `GPIOImplV1` or `GPIOImplV2` based on the `M5_UNIT_UNIFIED_USING_RMT_V2` preprocessor flag.

**Sources:** [src/m5_unit_component/adapter_gpio.hpp:40-163](), [src/m5_unit_component/adapter_gpio_v1.cpp:117-297](), [src/m5_unit_component/adapter_gpio_v2.cpp:140-196]()

---

## Version Selection Mechanism

The library uses conditional compilation to select between RMT v1 and v2 APIs based on the ESP-IDF version.

### Version Detection Flow

```mermaid
flowchart TD
    Start["Compilation Start"] --> CheckIDF["Check ESP-IDF Version"]
    CheckIDF --> IDF5{">= ESP-IDF 5.0.0?"}
    IDF5 -->|Yes| DefineV2["Define M5_UNIT_UNIFIED_USING_RMT_V2"]
    IDF5 -->|No| DefineV1["No special define<br/>(defaults to v1)"]
    DefineV2 --> CompileV2["Compile adapter_gpio_v2.cpp"]
    DefineV1 --> CompileV1["Compile adapter_gpio_v1.cpp"]
    CompileV2 --> CreateV2["AdapterGPIO constructor<br/>creates GPIOImplV2"]
    CompileV1 --> CreateV1["AdapterGPIO constructor<br/>creates GPIOImplV1"]
    CreateV2 --> IncludeV2["Include RMT v2 headers:<br/>rmt_tx.h, rmt_rx.h, rmt_encoder.h"]
    CreateV1 --> IncludeV1["Include RMT v1 headers:<br/>driver/rmt.h"]
```

The detection happens in [src/m5_unit_component/identify_functions.hpp:22-25]():

```cpp
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
#define M5_UNIT_UNIFIED_USING_RMT_V2
#define M5_UNIT_UNIFIED_USING_ADC_ONESHOT
#endif
```

Guard checks prevent mixing:
- [src/m5_unit_component/adapter_gpio_v1.cpp:307-309](): Prevents v1 from compiling when v2 is active
- [src/m5_unit_component/adapter_gpio_v2.cpp:418-420](): Prevents v2 from compiling when v1 symbols are present

**Sources:** [src/m5_unit_component/identify_functions.hpp:13-27](), [src/m5_unit_component/adapter_gpio_v1.cpp:13-19](), [src/m5_unit_component/adapter_gpio_v2.cpp:12-15]()

---

## GPIO Operations

The `GPIOImpl` base class provides fundamental GPIO operations independent of the RMT subsystem.

### GPIO Modes

| Mode Enum | ESP-IDF Configuration | Description |
|-----------|----------------------|-------------|
| `gpio::Mode::Input` | `GPIO_MODE_INPUT` | Digital input, no pull resistors |
| `gpio::Mode::Output` | `GPIO_MODE_OUTPUT` | Digital output |
| `gpio::Mode::Pullup` | `GPIO_MODE_INPUT` + `GPIO_PULLUP_ENABLE` | Input with pull-up |
| `gpio::Mode::InputPullup` | `GPIO_MODE_INPUT` + `GPIO_PULLUP_ENABLE` | Input with pull-up (alias) |
| `gpio::Mode::Pulldown` | `GPIO_MODE_INPUT` + `GPIO_PULLDOWN_ENABLE` | Input with pull-down |
| `gpio::Mode::InputPulldown` | `GPIO_MODE_INPUT` + `GPIO_PULLDOWN_ENABLE` | Input with pull-down (alias) |
| `gpio::Mode::OpenDrain` | `GPIO_MODE_OUTPUT_OD` + `GPIO_PULLUP_ENABLE` | Open-drain output with pull-up |
| `gpio::Mode::OutputOpenDrain` | `GPIO_MODE_OUTPUT_OD` | Open-drain output, no pull-up |
| `gpio::Mode::Analog` | `GPIO_MODE_DISABLE` | Analog mode (for ADC/DAC) |
| `gpio::Mode::RmtRX` | N/A | RMT receive mode |
| `gpio::Mode::RmtTX` | N/A | RMT transmit mode |
| `gpio::Mode::RmtRXTX` | N/A | RMT bidirectional mode |

The mode configuration table is defined at [src/m5_unit_component/adapter_gpio.cpp:45-145]() as `gpio_cfg_table[]`.

### Digital I/O Operations

```mermaid
graph LR
    subgraph "Digital Operations"
        WriteRX["writeDigitalRX(bool)"] --> WriteImpl["write_digital(rx_pin, bool)"]
        WriteTX["writeDigitalTX(bool)"] --> WriteImpl
        WriteImpl --> GPIOSet["gpio_set_level(pin, level)"]
        
        ReadRX["readDigitalRX(bool&)"] --> ReadImpl["read_digital(rx_pin, bool&)"]
        ReadTX["readDigitalTX(bool&)"] --> ReadImpl
        ReadImpl --> GPIOGet["gpio_get_level(pin)"]
    end
```

Implementation at [src/m5_unit_component/adapter_gpio.cpp:360-371]():
- `write_digital()`: Calls `gpio_set_level(pin, high)`
- `read_digital()`: Calls `gpio_get_level(pin)` and returns boolean state

### Analog I/O Operations

#### ADC (Analog-to-Digital Conversion)

The library supports ADC on multiple ESP32 variants with chip-specific GPIO-to-ADC channel mapping:

| Chip | ADC1 GPIOs | ADC2 GPIOs | Notes |
|------|-----------|-----------|-------|
| ESP32 | GPIO32-39 (channels 4-7, 0-3) | GPIO0, 2, 4, 12-15, 25-27 | ADC2 may conflict with WiFi |
| ESP32-S2/S3 | GPIO1-10 (channels 0-9) | GPIO11-20 (channels 0-9) | 10 channels each |
| ESP32-C3/C2 | GPIO0-4 (channels 0-4) | GPIO5 (channel 0) | Limited channels |
| ESP32-C6/H2 | GPIO0-6 (channels 0-6) | None | Single ADC unit |
| ESP32-P4 | GPIO16-23 (channels 0-7) | GPIO49-54 (channels 0-5) | Extended range |

The mapping tables are defined at [src/m5_unit_component/adapter_gpio.cpp:147-294]() as `gpio_to_adc_table[]`.

**ADC Implementation Differences:**

ESP-IDF 5.x (Oneshot API) at [src/m5_unit_component/adapter_gpio.cpp:406-438]():
```
1. Create adc_oneshot_unit_handle_t
2. Configure channel with adc_oneshot_chan_cfg_t (12-bit, 0-3.3V attenuation)
3. Read with adc_oneshot_read()
4. Delete handle with adc_oneshot_del_unit()
```

ESP-IDF 4.x (Legacy API) at [src/m5_unit_component/adapter_gpio.cpp:440-460]():
```
ADC1: adc1_config_width() + adc1_config_channel_atten() + adc1_get_raw()
ADC2: adc2_get_raw() (may fail if WiFi active)
```

#### DAC (Digital-to-Analog Conversion)

DAC is only supported on ESP32 GPIO25 and GPIO26. Implementation at [src/m5_unit_component/adapter_gpio.cpp:373-389]():
- Uses `dac_output_enable()` + `dac_output_voltage()` for ESP-IDF with DAC support
- Falls back to Arduino `analogWrite()` if DAC headers unavailable

### Pulse Measurement

The `pulse_in()` function measures pulse duration in microseconds at [src/m5_unit_component/adapter_gpio.cpp:463-499]():

```mermaid
sequenceDiagram
    participant App as Application
    participant PI as pulse_in()
    participant GPIO as gpio_get_level()
    participant Timer as esp_timer_get_time()
    
    App->>PI: pulse_in(duration, pin, state, timeout)
    PI->>Timer: start = get_time()
    
    loop Wait for previous pulse to end
        PI->>GPIO: Check if pin == state
        PI->>Timer: Check timeout
    end
    
    loop Wait for pulse to start
        PI->>GPIO: Check if pin == state
        PI->>Timer: Check timeout
    end
    
    PI->>Timer: pulse_start = get_time()
    
    loop Wait for pulse to end
        PI->>GPIO: Check if pin == state
        PI->>Timer: Check timeout
    end
    
    PI->>Timer: pulse_end = get_time()
    PI->>App: duration = pulse_end - pulse_start
```

**Parameters:**
- `duration`: Output variable receiving pulse duration in microseconds
- `pin`: GPIO pin number
- `state`: Logic level to measure (0 or 1)
- `timeout_us`: Maximum wait time in microseconds (default 30000)

**Returns:** `m5::hal::error::error_t::OK` on success, `TIMEOUT_ERROR` if pulse not detected within timeout.

**Sources:** [src/m5_unit_component/adapter_gpio.cpp:349-499]()

---

## RMT Transmission Fundamentals

Both RMT versions transmit and receive data as sequences of pulses encoded as level-duration pairs.

### RMT Data Format

```mermaid
graph LR
    subgraph "RMT Item/Symbol Structure"
        Item["32-bit Item/Symbol"] --> Dur0["duration0 (15 bits)"]
        Item --> Lvl0["level0 (1 bit)"]
        Item --> Dur1["duration1 (15 bits)"]
        Item --> Lvl1["level1 (1 bit)"]
    end
    
    subgraph "Encoding Example"
        Example["Pulse: 100ns high, 200ns low"] --> Encode["1 item:<br/>duration0=10 (if 1 tick=10ns)<br/>level0=1<br/>duration1=20<br/>level1=0"]
    end
```

- **RMT v1** uses `rmt_item32_t` (defined in `driver/rmt.h`)
- **RMT v2** uses `rmt_symbol_word_t` (defined in `driver/rmt_types.h`)
- Both are 32-bit structures with identical bit layout for compatibility

### Tick Time Configuration

The `adapter_config_t` structure specifies tick times in nanoseconds. The library calculates hardware clock dividers:

**RMT v1 Clock Divider Calculation** at [src/m5_unit_component/adapter_gpio.cpp:324-333]():
```
clk_div = (apb_freq_hz * tick_ns + 500) / 1,000,000,000
clk_div = clamp(clk_div, 1, 255)
```

**RMT v2 Resolution Calculation** at [src/m5_unit_component/adapter_gpio.cpp:335-345]():
```
target_hz = 1,000,000,000 / tick_ns
clk_div = (apb_freq_hz + target_hz/2) / target_hz
resolution_hz = apb_freq_hz / clk_div
```

**Sources:** [src/m5_unit_component/adapter_gpio.hpp:22-37](), [src/m5_unit_component/adapter_gpio.cpp:324-346]()

---

## RMT v1 Implementation

RMT v1 uses the legacy ESP-IDF 4.x driver with manual channel management and blocking operations.

### Channel Management

RMT v1 has a fixed number of channels (chip-dependent):
- **ESP32**: 8 channels (0-7), any can be TX or RX
- **ESP32-S3**: 8 channels, but RX limited to channels 4-7
- **ESP32-C6**: 4 channels, RX limited to channels 2-3

Channel allocation at [src/m5_unit_component/adapter_gpio_v1.cpp:20-47]():
- Global bitmap `using_rmt_channel_bits` tracks allocated channels
- `retrieve_available_rmt_channel()` finds first free channel
- `declrare_use_rmt_channel()` marks channel as in-use
- `clear_use_rmt_channel()` releases channel on destructor

### Configuration Structures

#### TX Configuration

Function `to_rmt_config_tx()` at [src/m5_unit_component/adapter_gpio_v1.cpp:49-60]() creates `rmt_config_t`:

| Field | Source | Description |
|-------|--------|-------------|
| `rmt_mode` | Constant | `RMT_MODE_TX` |
| `channel` | Auto-allocated | Retrieved from bitmap |
| `gpio_num` | Parameter | TX pin |
| `mem_block_num` | `cfg.tx.mem_blocks` | Memory blocks (1-8) |
| `clk_div` | Calculated | From `tick_ns` using APB frequency |
| `tx_config.loop_en` | `cfg.tx.loop_enabled` | Enable looping transmission |
| `tx_config.idle_output_en` | `cfg.tx.idle_output_enabled` | Drive idle level |
| `tx_config.idle_level` | `cfg.tx.idle_level_high` | Idle level (high/low) |

Signal inversion at [src/m5_unit_component/adapter_gpio_v1.cpp:168-170]():
```cpp
if (_adapter_cfg.tx.invert_signal) {
    gpio_matrix_out(_tx_config.gpio_num, _tx_config.channel + RMT_SIG_OUT0_IDX, true, false);
}
```

#### RX Configuration

Function `to_rmt_config_rx()` at [src/m5_unit_component/adapter_gpio_v1.cpp:62-74]() creates `rmt_config_t`:

| Field | Source | Description |
|-------|--------|-------------|
| `rmt_mode` | Constant | `RMT_MODE_RX` |
| `mem_block_num` | `cfg.rx.mem_blocks` | Memory blocks (1-8) |
| `clk_div` | Calculated | From `tick_ns` |
| `rx_config.filter_en` | `cfg.rx.filter_enabled` | Enable glitch filter |
| `rx_config.filter_ticks_thresh` | Calculated | `filter_ticks_threshold * 1000 / tick_ns` |
| `rx_config.idle_threshold` | Calculated | `idle_ticks_threshold * 1000 / tick_ns` |

### Initialization Sequence

```mermaid
sequenceDiagram
    participant App as Application
    participant Begin as GPIOImplV1::begin()
    participant RMT as ESP-IDF RMT Driver
    participant Ring as Ring Buffer
    
    App->>Begin: begin(adapter_config_t)
    
    alt TX Mode
        Begin->>Begin: retrieve_available_rmt_channel()
        Begin->>Begin: to_rmt_config_tx()
        Begin->>RMT: rmt_config(&_tx_config)
        Begin->>RMT: rmt_driver_install(channel, 0, 0)
        opt Invert Signal
            Begin->>RMT: gpio_matrix_out(..., invert=true)
        end
        Begin->>Begin: declrare_use_rmt_channel()
    end
    
    alt RX Mode
        Begin->>Begin: retrieve_available_rmt_channel(first)
        Begin->>Begin: to_rmt_config_rx()
        Begin->>RMT: rmt_config(&_rx_config)
        Begin->>RMT: rmt_driver_install(channel, ring_buffer_size, 0)
        opt Invert Signal
            Begin->>RMT: gpio_matrix_in(..., invert=true)
        end
        Begin->>RMT: rmt_rx_start(channel, true)
        Begin->>RMT: rmt_get_ringbuf_handle(&rb)
        Begin->>Ring: xRingbufferReceive() - discard garbage
        Begin->>Ring: vRingbufferReturnItem()
    end
    
    Begin->>App: return true
```

The RX channel starts immediately and discards initial garbage data at [src/m5_unit_component/adapter_gpio_v1.cpp:221-230]().

### Data Transmission

TX operation at [src/m5_unit_component/adapter_gpio_v1.cpp:235-258]():

```mermaid
flowchart TD
    Write["writeWithTransaction(data, len, waitMs)"] --> CheckCh{"Valid channel?"}
    CheckCh -->|No| Error["Return UNKNOWN_ERROR"]
    CheckCh -->|Yes| RMTWrite["rmt_write_items(channel, items, count, false)"]
    RMTWrite --> CheckWait{"waitMs > 0?"}
    CheckWait -->|No| Success["Return OK"]
    CheckWait -->|Yes| Wait["rmt_wait_tx_done(channel, waitMs)"]
    Wait --> WaitOK{"Success?"}
    WaitOK -->|Yes| Success
    WaitOK -->|No| Error
```

**Non-blocking mode:** `waitMs = 0` queues transmission and returns immediately.
**Blocking mode:** `waitMs > 0` waits for transmission completion.

### Data Reception

RX operation at [src/m5_unit_component/adapter_gpio_v1.cpp:260-293]():

```mermaid
flowchart TD
    Read["readWithTransaction(data, len)"] --> CheckCh{"Valid channel?"}
    CheckCh -->|No| Error["Return UNKNOWN_ERROR"]
    CheckCh -->|Yes| GetRB["rmt_get_ringbuf_handle(&rb)"]
    GetRB --> Receive["xRingbufferReceive(rb, &rx_size, 50ms)"]
    Receive --> GotData{"items != NULL?"}
    GotData -->|No| WriteZero["*(uint16_t*)data = 0"]
    GotData -->|Yes| CopyData["Copy rx_size bytes to data+2<br/>Write rx_size to data[0:1]"]
    CopyData --> Return["vRingbufferReturnItem(rb, items)"]
    WriteZero --> ReturnTimeout["Return TIMEOUT_ERROR"]
    Return --> ReturnOK["Return OK"]
```

**Output format:** First 2 bytes contain received length, followed by RMT items.

**Sources:** [src/m5_unit_component/adapter_gpio_v1.cpp:1-310]()

---

## RMT v2 Implementation

RMT v2 uses the modern ESP-IDF 5.x driver with automatic resource management, DMA support, and asynchronous callbacks.

### Key Improvements Over v1

| Feature | RMT v1 | RMT v2 |
|---------|--------|--------|
| Channel Management | Manual bitmap | Automatic allocation |
| Resource Cleanup | Manual uninstall | Automatic via handles |
| DMA Support | No | Yes (`flags.with_dma`) |
| RX Pattern | Ring buffer polling | ISR callback + FreeRTOS task |
| Memory Allocation | Fixed blocks | Configurable symbols |
| API Style | Blocking | Async with callbacks |

### Configuration Structures

#### TX Configuration

Function `to_rmt_tx_config()` at [src/m5_unit_component/adapter_gpio_v2.cpp:23-35]():

| Field | Source | Description |
|-------|--------|-------------|
| `gpio_num` | Parameter | TX pin |
| `clk_src` | `RMT_CLK_SRC_DEFAULT` | Clock source |
| `resolution_hz` | Calculated | From `tick_ns` and APB frequency |
| `mem_block_symbols` | `cfg.tx.mem_blocks * SOC_RMT_MEM_WORDS_PER_CHANNEL` | Memory size in symbols |
| `trans_queue_depth` | 4 | Transmission queue depth |
| `flags.with_dma` | `cfg.tx.with_dma` | Enable DMA transfers |
| `flags.io_loop_back` | `cfg.tx.loop_enabled` | Loopback mode |
| `flags.invert_out` | `cfg.tx.invert_signal` | Invert output signal |

#### RX Configuration

Function `to_rmt_rx_config()` at [src/m5_unit_component/adapter_gpio_v2.cpp:37-47]():

| Field | Source | Description |
|-------|--------|-------------|
| `gpio_num` | Parameter | RX pin |
| `clk_src` | `RMT_CLK_SRC_DEFAULT` | Clock source |
| `resolution_hz` | Calculated | From `tick_ns` |
| `mem_block_symbols` | `cfg.rx.mem_blocks * SOC_RMT_MEM_WORDS_PER_CHANNEL` | Memory size |
| `flags.with_dma` | `cfg.rx.with_dma` | Enable DMA |
| `flags.invert_in` | `cfg.rx.invert_signal` | Invert input signal |

### Initialization Sequence

```mermaid
sequenceDiagram
    participant App as Application
    participant Begin as GPIOImplV2::begin()
    participant RMT as ESP-IDF RMT v2 Driver
    participant Task as FreeRTOS
    participant Encoder as Copy Encoder
    
    App->>Begin: begin(adapter_config_t)
    
    alt TX Mode
        Begin->>Begin: to_rmt_tx_config()
        Begin->>RMT: rmt_new_tx_channel(&config, &_tx_handle)
        Begin->>RMT: rmt_enable(_tx_handle)
        Begin->>Begin: to_rmt_transmit_config()
    end
    
    alt RX Mode
        Begin->>Task: createReceiveTask()
        Task->>Task: xQueueCreate(16)
        Task->>Task: xTaskCreateUniversal(receive_loop_task)
        Begin->>Begin: heap_caps_malloc(size, DMA|32BIT)
        Begin->>Begin: to_rmt_rx_config()
        Begin->>RMT: rmt_new_rx_channel(&config, &_rx_handle)
        Begin->>RMT: rmt_rx_register_event_callbacks(&cbs, this)
        Note over Begin: StampS3 workaround: pulse GPIO
        Begin->>RMT: rmt_enable(_rx_handle)
        Begin->>Begin: to_rmt_receive_config()
        Begin->>RMT: rmt_receive(_rx_handle, buf, len, &config)
    end
    
    Begin->>Encoder: rmt_new_copy_encoder(&enc_cfg, &copy_encoder)
    Begin->>App: return true
```

The StampS3 workaround at [src/m5_unit_component/adapter_gpio_v2.cpp:257-267]() sends a reset pulse on the RX pin before starting reception.

### RX Callback and Task Architecture

```mermaid
flowchart TD
    subgraph "ISR Context"
        ISR["callbackReceive()<br/>(IRAM_ATTR)"] --> GetLen["Calculate received length:<br/>num_symbols * sizeof(rmt_symbol_word_t)"]
        GetLen --> Queue["xQueueSendFromISR(_receive_queue, &callback_data)"]
    end
    
    subgraph "Task Context"
        TaskLoop["receive_loop_task()"] --> WaitQueue["xQueueReceive(_receive_queue)"]
        WaitQueue --> GotData{"callback_struct_t<br/>received?"}
        GotData -->|Yes| CallLoop["me->receive_loop(len)"]
        CallLoop --> Lock["xSemaphoreTake(_sem)"]
        Lock --> Store["Store _receive_len"]
        Store --> Rearm["rmt_receive(_rx_handle, buf, len, &config)"]
        Rearm --> Unlock["xSemaphoreGive(_sem)"]
        Unlock --> TaskLoop
        GotData -->|No| TaskLoop
    end
    
    subgraph "Application Context"
        App["readWithTransaction()"] --> TakeSem["xSemaphoreTake(_sem)"]
        TakeSem --> CopyLen["Read _receive_len"]
        CopyLen --> CopyBuf["memcpy(data+2, _rx_buf, len)"]
        CopyBuf --> GiveSem["xSemaphoreGive(_sem)"]
    end
    
    ISR -.triggers.-> TaskLoop
    Store -.synchronizes.-> App
```

Implementation details:
- **ISR Callback** at [src/m5_unit_component/adapter_gpio_v2.cpp:395-404](): Runs in interrupt context, queues data length
- **Receive Task** at [src/m5_unit_component/adapter_gpio_v2.cpp:353-375](): Runs continuously, re-arms RMT receive after each packet
- **Semaphore Protection** at [src/m5_unit_component/adapter_gpio_v2.cpp:335-344](): Protects `_rx_buf` and `_receive_len` from concurrent access

### Data Transmission

TX operation at [src/m5_unit_component/adapter_gpio_v2.cpp:300-321]():

```mermaid
flowchart TD
    Write["writeWithTransaction(data, len, waitMs)"] --> CheckHandle{"Valid _tx_handle?"}
    CheckHandle -->|No| Error["Return UNKNOWN_ERROR"]
    CheckHandle -->|Yes| Transmit["rmt_transmit(_tx_handle,<br/>copy_encoder, data, len, &config)"]
    Transmit --> CheckWait{"waitMs > 0?"}
    CheckWait -->|No| Success["Return OK"]
    CheckWait -->|Yes| Wait["rmt_tx_wait_all_done(_tx_handle,<br/>waitMs == MAX ? -1 : waitMs)"]
    Wait --> WaitOK{"Success?"}
    WaitOK -->|Yes| Success
    WaitOK -->|No| Error
```

**Key differences from v1:**
- Uses `rmt_transmit()` instead of `rmt_write_items()`
- Requires `copy_encoder` to copy raw data
- Non-blocking by default (`queue_nonblocking = 1` in transmit config)

### Data Reception

RX operation at [src/m5_unit_component/adapter_gpio_v2.cpp:323-351]():

```mermaid
flowchart TD
    Read["readWithTransaction(data, len)"] --> CheckHandle{"Valid _rx_handle?"}
    CheckHandle -->|No| Error["Return UNKNOWN_ERROR"]
    CheckHandle -->|Yes| Lock["xSemaphoreTake(_sem, portMAX_DELAY)"]
    Lock --> ReadLen["rlen = min(_receive_len, len-2)"]
    ReadLen --> WriteLen["*(uint16_t*)data = rlen"]
    WriteLen --> Copy["memcpy(data+2, _rx_buf, rlen)"]
    Copy --> Unlock["xSemaphoreGive(_sem)"]
    Unlock --> CheckLen{"rlen > 0?"}
    CheckLen -->|Yes| Success["Return OK"]
    CheckLen -->|No| Error2["Return UNKNOWN_ERROR"]
```

**Output format:** Same as v1 - first 2 bytes contain length, followed by RMT symbols.

**Sources:** [src/m5_unit_component/adapter_gpio_v2.cpp:1-421]()

---

## Configuration Structure

The `gpio::adapter_config_t` structure defines all GPIO and RMT settings.

### adapter_config_t Structure

```mermaid
classDiagram
    class adapter_config_t {
        +Mode mode
        +tx_config_t tx
        +rx_config_t rx
    }
    
    class tx_config_t {
        +uint32_t tick_ns
        +uint8_t mem_blocks
        +bool loop_enabled
        +uint32_t loop_count
        +bool idle_output_enabled
        +bool idle_level_high
        +bool with_dma
        +bool invert_signal
    }
    
    class rx_config_t {
        +uint32_t tick_ns
        +uint8_t mem_blocks
        +uint16_t ring_buffer_size
        +bool filter_enabled
        +uint16_t filter_ticks_threshold
        +uint32_t idle_ticks_threshold
        +bool with_dma
        +bool invert_signal
    }
    
    adapter_config_t *-- tx_config_t
    adapter_config_t *-- rx_config_t
```

### Field Reference Table

#### TX Configuration Fields

| Field | Type | RMT v1 | RMT v2 | Description |
|-------|------|--------|--------|-------------|
| `tick_ns` | `uint32_t` | → `clk_div` | → `resolution_hz` | Time per tick in nanoseconds |
| `mem_blocks` | `uint8_t` | `mem_block_num` | → `mem_block_symbols` | Memory allocation (1-8) |
| `loop_enabled` | `bool` | `tx_config.loop_en` | `flags.io_loop_back` | Enable continuous transmission |
| `loop_count` | `uint32_t` | N/A | `transmit_config.loop_count` | Loop iterations (v2 only) |
| `idle_output_enabled` | `bool` | `tx_config.idle_output_en` | `transmit_config.flags.eot_level` | Drive idle level |
| `idle_level_high` | `bool` | `tx_config.idle_level` | `transmit_config.flags.eot_level` | Idle level state |
| `with_dma` | `bool` | N/A | `flags.with_dma` | Use DMA transfers (v2 only) |
| `invert_signal` | `bool` | `gpio_matrix_out()` | `flags.invert_out` | Invert output signal |

#### RX Configuration Fields

| Field | Type | RMT v1 | RMT v2 | Description |
|-------|------|--------|--------|-------------|
| `tick_ns` | `uint32_t` | → `clk_div` | → `resolution_hz` | Time per tick in nanoseconds |
| `mem_blocks` | `uint8_t` | `mem_block_num` | → `mem_block_symbols` | Memory allocation (1-8) |
| `ring_buffer_size` | `uint16_t` | `rmt_driver_install()` param | `heap_caps_malloc()` size | Buffer size in bytes |
| `filter_enabled` | `bool` | `rx_config.filter_en` | `signal_range_min_ns > 0` | Enable glitch filter |
| `filter_ticks_threshold` | `uint16_t` | `rx_config.filter_ticks_thresh` | → `signal_range_min_ns` | Minimum pulse width |
| `idle_ticks_threshold` | `uint32_t` | `rx_config.idle_threshold` | → `signal_range_max_ns` | Idle detection threshold |
| `with_dma` | `bool` | N/A | `flags.with_dma` | Use DMA transfers (v2 only) |
| `invert_signal` | `bool` | `gpio_matrix_in()` | `flags.invert_in` | Invert input signal |

**Default Configuration:** Components using GPIO typically provide default configurations in their `component_config_t` structures. See individual unit implementations for examples.

**Sources:** [src/m5_unit_component/types.hpp]() (structure definition not shown in provided files but referenced extensively)

---

## RMT Version Comparison Summary

### Feature Comparison Table

| Aspect | RMT v1 (ESP-IDF 4.x) | RMT v2 (ESP-IDF 5.x+) |
|--------|----------------------|-----------------------|
| **ESP-IDF Version** | < 5.0.0 | >= 5.0.0 |
| **Header Files** | `<driver/rmt.h>` | `<driver/rmt_tx.h>`, `<driver/rmt_rx.h>`, `<driver/rmt_encoder.h>` |
| **Channel Management** | Manual bitmap `using_rmt_channel_bits` | Automatic via opaque handles |
| **Resource Handles** | Integer channel IDs | `rmt_channel_handle_t`, `rmt_encoder_handle_t` |
| **Configuration** | Single `rmt_config_t` struct | Separate `rmt_tx_channel_config_t` / `rmt_rx_channel_config_t` |
| **Clock Configuration** | `clk_div` (1-255) | `resolution_hz` calculated from desired tick time |
| **Memory Allocation** | `mem_block_num` (1-8 blocks) | `mem_block_symbols` (multiples of `SOC_RMT_MEM_WORDS_PER_CHANNEL`) |
| **DMA Support** | Not available | `flags.with_dma` in channel config |
| **TX API** | `rmt_write_items()` + `rmt_wait_tx_done()` | `rmt_transmit()` + encoder + `rmt_tx_wait_all_done()` |
| **RX API** | Ring buffer polling with `xRingbufferReceive()` | ISR callback + FreeRTOS task + semaphore |
| **Signal Inversion** | Manual `gpio_matrix_out()`/`gpio_matrix_in()` | Built-in `flags.invert_out` / `flags.invert_in` |
| **Initialization** | `rmt_config()` + `rmt_driver_install()` + `rmt_rx_start()` | `rmt_new_*_channel()` + `rmt_enable()` + `rmt_receive()` |
| **Cleanup** | `rmt_*_stop()` + `rmt_driver_uninstall()` | `rmt_disable()` + `rmt_del_channel()` |
| **Concurrency** | Ring buffer provides basic thread safety | Explicit semaphore protection required |
| **Encoder System** | Not required | Mandatory (library uses `copy_encoder`) |

### Code Structure Comparison

```mermaid
graph TB
    subgraph "RMT v1 Architecture"
        V1Begin["GPIOImplV1::begin()"] --> V1Bitmap["Check using_rmt_channel_bits"]
        V1Bitmap --> V1Config["rmt_config(&cfg)"]
        V1Config --> V1Install["rmt_driver_install()"]
        V1Install --> V1Start["rmt_rx_start() if RX"]
        
        V1Write["writeWithTransaction()"] --> V1WriteFn["rmt_write_items()"]
        V1WriteFn --> V1Wait["rmt_wait_tx_done() if blocking"]
        
        V1Read["readWithTransaction()"] --> V1Ring["xRingbufferReceive()"]
        V1Ring --> V1Return["vRingbufferReturnItem()"]
    end
    
    subgraph "RMT v2 Architecture"
        V2Begin["GPIOImplV2::begin()"] --> V2Task["createReceiveTask()"]
        V2Task --> V2NewCh["rmt_new_*_channel()"]
        V2NewCh --> V2Enable["rmt_enable()"]
        V2Enable --> V2Receive["rmt_receive() if RX"]
        
        V2Write["writeWithTransaction()"] --> V2Trans["rmt_transmit(copy_encoder)"]
        V2Trans --> V2WaitTx["rmt_tx_wait_all_done() if blocking"]
        
        V2Read["readWithTransaction()"] --> V2Sem["xSemaphoreTake()"]
        V2Sem --> V2Copy["memcpy from _rx_buf"]
        V2Copy --> V2Give["xSemaphoreGive()"]
        
        V2ISR["callbackReceive() ISR"] --> V2Queue["xQueueSendFromISR()"]
        V2Queue --> V2TaskLoop["receive_loop_task()"]
        V2TaskLoop --> V2Rearm["rmt_receive() re-arm"]
    end
```

**Migration considerations:**
- v2 requires more initial setup (encoder, task creation)
- v2 provides better resource management (automatic cleanup)
- v2 enables higher throughput via DMA
- v2 has lower latency RX via interrupts vs polling
- Both versions expose the same public API via `AdapterGPIO`

**Sources:** [src/m5_unit_component/adapter_gpio_v1.cpp:1-310](), [src/m5_unit_component/adapter_gpio_v2.cpp:1-421]()

---

## Usage Example

Components using GPIO/RMT typically:
1. Instantiate `AdapterGPIO` with pin numbers
2. Configure mode and parameters via `adapter_config_t`
3. Call `begin()` to initialize hardware
4. Use transaction methods for RMT communication
5. Use digital/analog methods for GPIO operations

Example flow for a hypothetical RF433 transmitter:

```mermaid
sequenceDiagram
    participant Unit as UnitRF433TX
    participant Adapter as AdapterGPIO
    participant Impl as GPIOImpl (v1 or v2)
    participant HW as ESP-IDF RMT Driver
    
    Unit->>Adapter: new AdapterGPIO(-1, tx_pin)
    Note over Adapter,Impl: Constructor creates GPIOImplV1 or GPIOImplV2
    
    Unit->>Unit: Setup adapter_config_t<br/>mode=RmtTX, tick_ns=1000
    Unit->>Adapter: begin(config)
    Adapter->>Impl: begin(config)
    Impl->>HW: Initialize TX channel
    HW-->>Impl: Channel ready
    Impl-->>Adapter: true
    Adapter-->>Unit: true
    
    Unit->>Unit: Encode RF data into rmt_item32_t[]
    Unit->>Adapter: writeWithTransaction(items, len, 100ms)
    Adapter->>Impl: writeWithTransaction(items, len, 100ms)
    Impl->>HW: rmt_write_items() or rmt_transmit()
    HW->>HW: Transmit pulses
    HW-->>Impl: Transmission complete
    Impl-->>Adapter: OK
    Adapter-->>Unit: OK
```

For concrete implementations, see specific unit classes like `UnitRF433TX` or `UnitRF433R` which use this adapter.

**Sources:** All files in this document
