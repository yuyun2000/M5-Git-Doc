M5UnitUnified Multiple Units Demo

# Multiple Units Demo

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [examples/demo/MultipleUnits/main/MultipleUnits.cpp](examples/demo/MultipleUnits/main/MultipleUnits.cpp)
- [examples/demo/MultipleUnits/src/ui/ui_UnitHEART.cpp](examples/demo/MultipleUnits/src/ui/ui_UnitHEART.cpp)
- [examples/demo/MultipleUnits/src/ui/ui_UnitHEART.hpp](examples/demo/MultipleUnits/src/ui/ui_UnitHEART.hpp)

</details>



This document describes the most complex integration pattern available in M5UnitUnified: a multi-unit system with hub topology, concurrent FreeRTOS tasks, semaphore-based synchronization, and real-time UI rendering. This pattern demonstrates advanced capabilities including adapter sharing, self-update mode, circular buffering, and lock-free data pipelines.

For simpler patterns, see [Simple Pattern](#5.1), [Component-Only Pattern](#5.2), and [Self-Update Pattern](#5.3). For information about hub units and parent-child relationships, see [Parent-Child Hierarchies](#3.4).

## Purpose and Scope

The Multiple Units Demo showcases a production-ready architecture for building multi-sensor data acquisition systems with real-time visualization. It addresses three key challenges:

1. **Hub Topology**: Connecting multiple I2C units through a single `UnitPaHub2` multiplexer
2. **Concurrent Updates**: Running independent FreeRTOS tasks per unit with semaphore-protected I2C access
3. **Real-Time UI**: Lock-based data transfer from update tasks to UI tasks with split-screen rendering

This pattern is appropriate for applications requiring:
- Multiple sensors with different sampling rates
- Non-blocking sensor updates during UI rendering
- Complex LCD visualizations updated at high frame rates
- Resource-constrained devices requiring careful memory and CPU management

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:1-16]()

## Hardware Topology

The demo requires specific hardware connected in a hub topology:

```mermaid
graph TB
    subgraph "M5Stack Core with LCD"
        Core["M5Stack Core<br/>M5.begin()<br/>Wire at 400kHz"]
        LCD["LCD Display<br/>Split-screen rendering"]
    end
    
    subgraph "UnitPaHub2 at address 0x71"
        Hub["UnitPaHub2<br/>I2C Channel Multiplexer"]
    end
    
    subgraph "Channel 0"
        Vmeter["UnitVmeter<br/>ADS1115-based<br/>64 samples/sec"]
    end
    
    subgraph "Channel 1"
        TVOC["UnitTVOC<br/>SGP30-based<br/>10 samples/sec"]
    end
    
    subgraph "Channel 2"
        ENV3["UnitENV3<br/>Composite Unit"]
        SHT30["SHT30<br/>Temperature/Humidity<br/>10 samples/sec"]
        QMP6988["QMP6988<br/>Pressure<br/>16 samples/sec"]
        
        ENV3 --> SHT30
        ENV3 --> QMP6988
    end
    
    subgraph "Channel 3"
        Heart["UnitHEART<br/>MAX30100-based<br/>100 samples/sec"]
    end
    
    Core -->|"Wire (I2C)"| Hub
    Hub -->|"selectChannel(0)"| Vmeter
    Hub -->|"selectChannel(1)"| TVOC
    Hub -->|"selectChannel(2)"| ENV3
    Hub -->|"selectChannel(3)"| Heart
    
    Core --> LCD
```

**Hardware Configuration Details:**

| Component | I2C Address | Channel | Sampling Rate | Stored Buffer Size |
|-----------|-------------|---------|---------------|-------------------|
| UnitPaHub2 | 0x71 | Parent | N/A | N/A |
| UnitVmeter | Default | 0 | 64 Hz | 64 elements |
| UnitTVOC | Default | 1 | 10 Hz | 10 elements |
| UnitENV3.SHT30 | Default | 2 | 10 Hz | 10 elements |
| UnitENV3.QMP6988 | Default | 2 | 16 Hz | 16 elements |
| UnitHEART | Default | 3 | 100 Hz | 160 elements |

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:9-16](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:45-53]()

## Component Configuration

All components in this demo use `self_update = true` mode, which disables automatic updates during `Units.update()` calls. This allows each unit to be updated by its dedicated FreeRTOS task at optimal rates.

### Configuration Pattern

Each unit follows this configuration pattern before `Units.begin()`:

```mermaid
graph LR
    A["Get component_config()"] --> B["Set self_update = true"]
    B --> C["Set stored_size"]
    C --> D["Set component_config()"]
    D --> E["Get config()"]
    E --> F["Set device-specific params"]
    F --> G["Set config()"]
```

**UnitVmeter Configuration:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:65-76]() demonstrates:
- `self_update = true`: Manual updates only
- `stored_size = 64`: Circular buffer for 64 ADC readings
- `rate = ads111x::Sampling::Rate64`: 64 measurements per second

**UnitTVOC Configuration:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:78-88]() demonstrates:
- `self_update = true`: Manual updates only
- `stored_size = 1000 / cfg.interval`: Dynamic buffer sizing based on interval
- `interval = 100`: 10 measurements per second (SGP30 requires 12ms per read)

**UnitENV3 Child Components:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:90-112]() configures both child sensors:
- SHT30: `mps = sht30::MPS::Ten` (10 measurements per second), `stored_size = 10`
- QMP6988: `standby = qmp6988::Standby::Time50ms` (approximately 16 measurements per second), `stored_size = 16`

**UnitHEART Configuration:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:114-119]() demonstrates:
- `stored_size = 160`: Large buffer for high-frequency pulse oximetry data
- Sampling rate configured via `unitHeart.config().sampling_rate`

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:62-127]()

## Registration and Initialization

The hub topology is constructed using parent-child relationships before calling `Units.begin()`:

```mermaid
sequenceDiagram
    participant App as "Application setup()"
    participant Hub as "unitPaHub"
    participant Units as "Units (UnitUnified)"
    participant Wire as "Wire (TwoWire)"
    
    App->>Wire: Wire.begin(sda, scl, 400000U)
    
    App->>Hub: unitPaHub.add(unitVmeter, 0)
    Note over Hub: Assigns channel 0<br/>Creates parent-child link
    
    App->>Hub: unitPaHub.add(unitTVOC, 1)
    Note over Hub: Assigns channel 1
    
    App->>Hub: unitPaHub.add(unitENV3, 2)
    Note over Hub: Assigns channel 2<br/>ENV3 has 2 children
    
    App->>Hub: unitPaHub.add(unitHeart, 3)
    Note over Hub: Assigns channel 3
    
    App->>Units: Units.add(unitPaHub, Wire)
    Note over Units: Assigns Wire adapter<br/>to hub and all children
    
    App->>Units: Units.begin()
    Note over Units: Recursively calls begin()<br/>on hub and all children
```

**Key Methods:**

- `unitPaHub.add(child, channel)`: Establishes parent-child relationship and assigns hub channel [examples/demo/MultipleUnits/main/MultipleUnits.cpp:361-364]()
- `Units.add(unitPaHub, Wire)`: Registers hub with `UnitUnified` manager and propagates Wire adapter to all children via `shared_ptr` [examples/demo/MultipleUnits/main/MultipleUnits.cpp:365]()
- `Units.begin()`: Initializes entire component hierarchy [examples/demo/MultipleUnits/main/MultipleUnits.cpp:366]()

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:356-373]()

## Concurrent Update Architecture

Each unit is updated by a dedicated FreeRTOS task running on `PRO_CPU_NUM` with semaphore-protected I2C access:

```mermaid
graph TB
    subgraph "FreeRTOS Tasks on PRO_CPU"
        Task_V["update_vmeter<br/>Priority: 2<br/>Stack: 8192"]
        Task_T["update_tvoc<br/>Priority: 1<br/>Stack: 8192"]
        Task_S["update_sht30<br/>Priority: 1<br/>Stack: 8192"]
        Task_Q["update_qmp6988<br/>Priority: 1<br/>Stack: 8192"]
        Task_H["update_heart<br/>Priority: 1<br/>Stack: 8192"]
    end
    
    Sem["_updateLock<br/>SemaphoreHandle_t<br/>Binary Semaphore"]
    
    Task_V --> Sem
    Task_T --> Sem
    Task_S --> Sem
    Task_Q --> Sem
    Task_H --> Sem
    
    Sem --> I2C["I2C Bus<br/>Wire"]
    
    I2C --> Hub["UnitPaHub2<br/>selectChannel()"]
    
    Hub --> Units["Child Units<br/>update() calls"]
    
    Units --> Buffer["CircularBuffer<br/>stored_size elements"]
    
    Buffer --> UI["UI Classes<br/>Lock-protected push"]
```

**Task Creation:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:386-392]() creates five concurrent tasks:

```
xTaskCreateUniversal(update_vmeter, "vmeter", 8192, nullptr, 2, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_tvoc, "tvoc", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_sht30, "sht30", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_qmp6988, "qmp6988", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_heart, "heart", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
```

Note: `update_vmeter` has higher priority (2) to ensure voltage measurements are not starved.

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:386-392]()

## Synchronization Mechanism

I2C bus access is protected by a binary semaphore `_updateLock` to prevent concurrent transactions:

```mermaid
stateDiagram-v2
    [*] --> TaskRunning: Task wakes
    
    TaskRunning --> WaitingSemaphore: xSemaphoreTake(_updateLock, portMAX_DELAY)
    
    WaitingSemaphore --> HasLock: Semaphore acquired
    
    HasLock --> I2CTransaction: unit.update()
    
    note right of I2CTransaction
        update() internally calls:
        1. selectChannel() on parent hub
        2. I2C read/write transactions
        3. Store data in CircularBuffer
    end note
    
    I2CTransaction --> ReleaseLock: xSemaphoreGive(_updateLock)
    
    ReleaseLock --> CheckData: if (!unit.empty())
    
    CheckData --> TryUILock: Try UI lock with timeout 0
    
    TryUILock --> TransferData: If UI lock acquired
    TryUILock --> TaskDelay: If UI locked, skip
    
    TransferData --> ReleaseUILock: Transfer data to UI buffer
    
    ReleaseUILock --> TaskDelay: m5::utility::delay(1)
    
    TaskDelay --> TaskRunning: Loop continues
```

**Semaphore Pattern Example (UnitVmeter):**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:136-140]() demonstrates the critical section:

```cpp
xSemaphoreTake(_updateLock, portMAX_DELAY);  // Block until lock acquired
unitVmeter.update();                          // Exclusive I2C access
xSemaphoreGive(_updateLock);                  // Release immediately
```

**UI Lock Pattern:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:144-151]() demonstrates non-blocking UI data transfer:

```cpp
if (vmeterSmallUI.lock(ui_take_wait)) {      // ui_take_wait = 0 (non-blocking)
    mcnt += unitVmeter.available();
    while (unitVmeter.available()) {
        vmeterSmallUI.push_back(unitVmeter.voltage());
        unitVmeter.discard();
    }
    vmeterSmallUI.unlock();
}
```

If the UI is locked (busy rendering), the task skips data transfer and continues updating. This prevents task starvation.

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:59-60](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:130-165]()

## Data Flow Pipeline

Data flows through multiple stages from hardware sensor to LCD display:

```mermaid
graph LR
    subgraph "Stage 1: Hardware Acquisition"
        Sensor["Sensor<br/>Hardware"]
        I2C["I2C Transaction<br/>Wire.requestFrom()"]
        Sensor --> I2C
    end
    
    subgraph "Stage 2: Component Storage"
        Update["unit.update()<br/>Semaphore-protected"]
        CircBuf["CircularBuffer<br/>stored_size elements"]
        I2C --> Update
        Update --> CircBuf
    end
    
    subgraph "Stage 3: Task-to-UI Transfer"
        Available["unit.available()"]
        GetData["unit.voltage() / ir() / etc"]
        Discard["unit.discard()"]
        
        CircBuf --> Available
        Available -->|"if > 0"| GetData
        GetData --> Discard
    end
    
    subgraph "Stage 4: UI Intermediate Buffer"
        UILock["uiSmallUI.lock(0)"]
        UIPush["uiSmallUI.push_back()"]
        UIUnlock["uiSmallUI.unlock()"]
        
        GetData --> UILock
        UILock -->|"if acquired"| UIPush
        UIPush --> Discard
        Discard --> UIUnlock
    end
    
    subgraph "Stage 5: UI Processing"
        UIUpdate["uiSmallUI.update()<br/>Main loop()"]
        Plotter["Plotter::push_back()"]
        
        UIUnlock --> UIUpdate
        UIUpdate --> Plotter
    end
    
    subgraph "Stage 6: LCD Rendering"
        Sprite["LGFX_Sprite<br/>Double-buffered"]
        DrawUI["drawUI()<br/>All units"]
        PushSprite["sprite.pushSprite()"]
        
        Plotter --> Sprite
        Sprite --> DrawUI
        DrawUI --> PushSprite
    end
```

**Data Access Methods:**

- `unit.available()`: Returns number of unread elements in circular buffer
- `unit.empty()`: Returns `true` if circular buffer is empty
- `unit.voltage()` / `unit.ir()` / `unit.temperature()`: Returns oldest element
- `unit.discard()`: Removes oldest element from buffer
- `unit.latest()`: Returns newest element without removal
- `unit.flush()`: Clears entire buffer

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:143-151](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:232-238]()

## Task Implementation Patterns

### Standard Update Task (UnitVmeter)

The standard pattern reads all available data and transfers to UI:

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:130-165]()

**Key Characteristics:**
- Infinite loop with 1ms delay
- Semaphore-protected `update()` call
- Transfers all available data with `while (unitVmeter.available())`
- Uses `discard()` to remove processed elements
- Logs measurements per second (MPS) for debugging

### Warmup Task (UnitTVOC)

UnitTVOC requires a 15-second warmup period for the SGP30 sensor:

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:168-216]()

**Key Characteristics:**
- Initial loop waits for `canMeasurePeriodic()` to return `true`
- 1-second delays during warmup phase
- Switches to standard update loop after warmup
- SGP30 measurement takes 12ms, affecting overall system timing

### Latest-Only Task (UnitSHT30/QMP6988)

Environmental sensors use `latest()` and `flush()` instead of processing all elements:

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:232-238]()

```cpp
if (!unitSHT30.empty()) {
    if (env3SmallUI.lock(ui_take_wait)) {
        mcnt += unitSHT30.available();
        auto latest = unitSHT30.latest();              // Get newest only
        env3SmallUI.sht30_push_back(latest.temperature(), latest.humidity());
        unitSHT30.flush();                             // Discard all
        env3SmallUI.unlock();
    }
}
```

This pattern is appropriate for slowly-changing values where only the current state matters.

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:218-253](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:255-290]()

## UI Rendering System

The demo uses split-screen rendering with double-buffered sprites to achieve high frame rates without flickering:

```mermaid
graph TB
    subgraph "Main loop() Thread"
        LoopStart["loop() iteration"]
        M5Update["M5.update()"]
        UIUpdates["UI update() calls<br/>vmeterSmallUI.update()<br/>tvocSmallUI.update()<br/>etc"]
        
        LoopStart --> M5Update
        M5Update --> UIUpdates
    end
    
    subgraph "Split-Screen Rendering"
        Split["Split screen into 4 strips<br/>strip_height = lcd.height() / 4"]
        
        Strip0["Strip 0: offset = 0"]
        Strip1["Strip 1: offset = -strip_height"]
        Strip2["Strip 2: offset = -strip_height*2"]
        Strip3["Strip 3: offset = -strip_height*3"]
        
        Split --> Strip0
        Split --> Strip1
        Split --> Strip2
        Split --> Strip3
    end
    
    subgraph "Double-Buffered Sprites"
        Sprite0["strips[0]<br/>LGFX_Sprite"]
        Sprite1["strips[1]<br/>LGFX_Sprite"]
        
        Current["current ^= 1<br/>Alternate sprites"]
    end
    
    subgraph "Rendering Steps per Strip"
        Clear["sprite.clear()"]
        DrawUI["drawUI(sprite, 0, offset)"]
        Push["sprite.pushSprite(&lcd, 0, -offset)"]
        
        Clear --> DrawUI
        DrawUI --> Push
    end
    
    UIUpdates --> Split
    
    Strip0 --> Sprite0
    Strip1 --> Sprite1
    Strip2 --> Sprite0
    Strip3 --> Sprite1
    
    Sprite0 --> Current
    Sprite1 --> Current
    Current --> Clear
    
    Push --> LoopStart
```

**Screen Layout:**

The display is divided into a 2×2 grid:

| Top-Left | Top-Right |
|----------|-----------|
| UnitVmeter UI | UnitTVOC UI |
| **Bottom-Left** | **Bottom-Right** |
| UnitENV3 UI | UnitHEART UI |

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:330-336]()

**Sprite Configuration:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:345-352]() creates two sprites:
- `setPsram(false)`: Store in internal RAM for speed
- `createSprite(lcd.width(), strip_height)`: Each sprite is full-width, quarter-height
- Double buffering prevents tearing during rendering

**Rendering Loop:**

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:421-431]() implements strip-based rendering:

```cpp
uint32_t cnt{SPLIT_NUM};  // 4 strips
while (cnt--) {
    auto& spr = strips[current];
    spr.clear();
    drawUI(spr, 0, offset);           // Draw with vertical offset
    spr.pushSprite(&lcd, 0, -offset); // Push to correct screen position
    current ^= 1;                     // Alternate sprites
    offset -= strip_height;           // Move to next strip
}
```

This approach minimizes memory usage (only 2 quarter-height sprites instead of 1 full-height sprite) while maintaining smooth updates.

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:39-42](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:345-352](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:395-432]()

## Performance Monitoring

Each task logs its update frequency for performance validation:

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:156-163]()

```cpp
++fcnt;  // Frame counter
auto now = m5::utility::millis();
if (now >= start_at + 1000) {
    mps = fcnt;  // Measurements per second
    M5_LOGD("Vmeter:%u (%u)", mps, mcnt);  // mcnt = measurements processed
    fcnt = mcnt = 0;
    start_at    = now;
}
```

The main loop also tracks rendering frame rate:

[examples/demo/MultipleUnits/main/MultipleUnits.cpp:397-407]()

**Typical Performance Metrics:**
- Vmeter: 64 Hz (configured rate)
- TVOC: 10 Hz (limited by SGP30 read time)
- SHT30: 10 Hz
- QMP6988: ~16 Hz
- HEART: 100 Hz (MAX30100 sampling rate)
- LCD FPS: 30-60 FPS (depends on device)

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:132-163](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:397-407]()

## Memory Management

The demo carefully manages memory to fit on resource-constrained devices:

**Circular Buffer Sizing:**

Each component's `stored_size` is tuned to balance latency and memory:

| Component | stored_size | Bytes per Element | Approx. Memory |
|-----------|-------------|-------------------|----------------|
| UnitVmeter | 64 | 8 (voltage + timestamp) | 512 bytes |
| UnitTVOC | 10 | 16 (CO2 + TVOC + timestamp) | 160 bytes |
| UnitSHT30 | 10 | 16 (temp + humidity + timestamp) | 160 bytes |
| UnitQMP6988 | 16 | 16 (temp + pressure + timestamp) | 256 bytes |
| UnitHEART | 160 | 16 (IR + Red + timestamp) | 2560 bytes |

Total circular buffer memory: ~3.6 KB

**Task Stack Allocation:**

All tasks use 8192 bytes (8 KB) stack [examples/demo/MultipleUnits/main/MultipleUnits.cpp:388-392]()

**Sprite Memory:**

- 2 sprites × (`lcd.width()` × `lcd.height() / 4`) × 2 bytes (RGB565)
- For 320×240 display: 2 × (320 × 60) × 2 = 76.8 KB

Total approximate memory usage: ~100 KB + heap allocations for UI components

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:66-118](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:383]()

## Summary of Key Techniques

This demo integrates multiple advanced patterns:

1. **Hub Topology**: `UnitPaHub2` multiplexes 4 child units with automatic channel selection
2. **Self-Update Mode**: All components use `self_update = true` for manual task-based updates
3. **FreeRTOS Concurrency**: 5 independent tasks with semaphore-protected I2C access
4. **Lock-Free Data Transfer**: Non-blocking UI locks prevent task starvation
5. **Circular Buffering**: Tuned `stored_size` values balance latency and memory
6. **Split-Screen Rendering**: Double-buffered sprites minimize memory while preventing tearing
7. **Performance Monitoring**: Per-task logging validates sampling rates

This architecture serves as a reference implementation for complex multi-sensor systems requiring real-time performance on resource-constrained embedded devices.

Sources: [examples/demo/MultipleUnits/main/MultipleUnits.cpp:1-433]()
