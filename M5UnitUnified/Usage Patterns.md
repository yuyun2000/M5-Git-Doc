M5UnitUnified Usage Patterns

# Usage Patterns

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [examples/Basic/ComponentOnly/ComponentOnly.ino](examples/Basic/ComponentOnly/ComponentOnly.ino)
- [examples/Basic/ComponentOnly/main/ComponentOnly.cpp](examples/Basic/ComponentOnly/main/ComponentOnly.cpp)
- [examples/Basic/SelfUpdate/SelfUpdate.ino](examples/Basic/SelfUpdate/SelfUpdate.ino)
- [examples/Basic/SelfUpdate/main/SelfUpdate.cpp](examples/Basic/SelfUpdate/main/SelfUpdate.cpp)
- [examples/Basic/Simple/Simple.ino](examples/Basic/Simple/Simple.ino)
- [examples/Basic/Simple/main/Simple.cpp](examples/Basic/Simple/main/Simple.cpp)
- [examples/demo/MultipleUnits/main/MultipleUnits.cpp](examples/demo/MultipleUnits/main/MultipleUnits.cpp)
- [examples/demo/MultipleUnits/src/ui/ui_UnitHEART.cpp](examples/demo/MultipleUnits/src/ui/ui_UnitHEART.cpp)
- [examples/demo/MultipleUnits/src/ui/ui_UnitHEART.hpp](examples/demo/MultipleUnits/src/ui/ui_UnitHEART.hpp)

</details>



## Purpose and Scope

This document describes the four primary integration patterns for using M5UnitUnified in applications, ranging from simple single-unit scenarios to complex multi-unit systems with concurrent sensor polling. Each pattern addresses different application requirements regarding update control, resource management, and system complexity.

For details about the underlying Component lifecycle and parent-child relationships, see [Parent-Child Hierarchies](#3.4). For information about the adapter system that enables communication, see [Adapter Pattern](#3.3).

---

## Pattern Overview

M5UnitUnified supports four distinct integration patterns, each optimized for different use cases:

| Pattern | Manager | Update Control | Concurrency | Typical Use Case |
|---------|---------|----------------|-------------|------------------|
| Simple | `UnitUnified` | Centralized via `Units.update()` | Single-threaded | Basic applications with 1-3 units, simple polling |
| Component-Only | None | Manual via `component.update()` | Single-threaded | Single-unit applications, minimal overhead |
| Self-Update | `UnitUnified` | Async via FreeRTOS task | Multi-threaded | Real-time sensor polling without blocking main loop |
| Multiple Units | `UnitUnified` | Per-unit async tasks | Multi-threaded | Complex multi-sensor systems with hub topology |

```mermaid
graph TB
    subgraph "Pattern Decision Tree"
        START["Application Requirements"]
        
        Q1{"Number of units?"}
        Q2{"Need centralized<br/>management?"}
        Q3{"Need async<br/>updates?"}
        Q4{"Complex topology<br/>with hub?"}
        
        SIMPLE["Simple Pattern<br/>━━━━━━━━━━━━<br/>Units.add()<br/>Units.update()"]
        COMP["Component-Only<br/>━━━━━━━━━━━━<br/>unit.assign()<br/>unit.update()"]
        SELF["Self-Update<br/>━━━━━━━━━━━━<br/>self_update=true<br/>xTaskCreate()"]
        MULTI["Multiple Units<br/>━━━━━━━━━━━━<br/>Hub + Children<br/>Per-unit tasks<br/>Semaphore"]
        
        START --> Q1
        Q1 -->|Single| Q2
        Q1 -->|Multiple| Q3
        
        Q2 -->|No| COMP
        Q2 -->|Yes| SIMPLE
        
        Q3 -->|No| SIMPLE
        Q3 -->|Yes| Q4
        
        Q4 -->|No| SELF
        Q4 -->|Yes| MULTI
    end
    
    style SIMPLE fill:#f9f9f9
    style COMP fill:#f9f9f9
    style SELF fill:#f9f9f9
    style MULTI fill:#f9f9f9
```

**Sources:** [examples/Basic/Simple/main/Simple.cpp](), [examples/Basic/ComponentOnly/main/ComponentOnly.cpp](), [examples/Basic/SelfUpdate/main/SelfUpdate.cpp](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp]()

---

## Simple Pattern (Standard Manager)

The Simple Pattern uses the `m5::unit::UnitUnified` manager to centralize component registration, initialization, and periodic updates. This is the recommended starting point for most applications.

### Characteristics

- Centralized management via `Units` singleton
- Sequential updates in main loop via `Units.update()`
- Minimal boilerplate code
- Automatic parent-child relationship handling
- Single-threaded execution

### Typical Workflow

```mermaid
sequenceDiagram
    participant App as "Application setup()"
    participant M5 as "M5.begin()"
    participant Wire as "Wire.begin()"
    participant Units as "UnitUnified Units"
    participant Unit as "UnitCO2 unit"
    participant Loop as "Application loop()"
    
    App->>M5: Initialize M5Stack device
    App->>Wire: begin(sda, scl, 400kHz)
    App->>Units: add(unit, Wire)
    Note over Units,Unit: Assigns Wire adapter to unit<br/>Registers in _units vector
    App->>Units: begin()
    Note over Units,Unit: Calls unit.begin()<br/>Initializes hardware
    
    Loop->>Units: update()
    Note over Units: Iterates _units vector
    Units->>Unit: update()
    Note over Unit: Reads sensor data<br/>Updates internal state
    Loop->>Unit: Check updated() flag
    alt Data Available
        Loop->>Unit: Access measurement methods<br/>(co2(), temperature(), humidity())
    end
```

**Sources:** [examples/Basic/Simple/main/Simple.cpp:1-42]()

### Code Structure

The Simple Pattern follows this structure in [examples/Basic/Simple/main/Simple.cpp]():

**Global Scope:**
```cpp
m5::unit::UnitUnified Units;  // Manager instance (line 14)
m5::unit::UnitCO2 unit;        // Unit instance (line 15)
```

**setup() Function ([lines 17-32]()):**
1. `M5.begin()` - Initialize M5Stack device
2. `M5.getPin()` - Retrieve SDA/SCL pin numbers
3. `Wire.begin(sda, scl, 400000U)` - Initialize I2C bus
4. `Units.add(unit, Wire)` - Register unit with manager, assign Wire adapter
5. `Units.begin()` - Initialize all registered units

**loop() Function ([lines 34-42]()):**
1. `M5.update()` - Update M5Stack system state
2. `Units.update()` - Update all registered units sequentially
3. `if (unit.updated())` - Check if new data is available
4. Access measurement methods: `unit.co2()`, `unit.temperature()`, `unit.humidity()`

### When to Use

- Applications with 1-5 units that don't require high-frequency polling
- Prototyping and testing scenarios
- Simple monitoring applications where 100-1000ms update intervals are acceptable
- Learning the library basics

**Sources:** [examples/Basic/Simple/main/Simple.cpp]()

---

## Component-Only Pattern

The Component-Only Pattern bypasses the `UnitUnified` manager entirely, providing direct control over component lifecycle and updates. This reduces overhead and gives fine-grained control.

### Characteristics

- No manager overhead or registration
- Direct component control via `assign()` and `begin()`
- Manual `update()` calls in application loop
- Suitable for single-unit applications
- Slightly lower memory footprint

### Typical Workflow

```mermaid
sequenceDiagram
    participant App as "Application setup()"
    participant M5 as "M5.begin()"
    participant Wire as "Wire.begin()"
    participant Unit as "UnitCO2 unit"
    participant Loop as "Application loop()"
    
    App->>M5: Initialize M5Stack device
    App->>Wire: begin(sda, scl, 400kHz)
    App->>Unit: assign(Wire)
    Note over Unit: Creates shared_ptr to WireImpl adapter<br/>Stores in _adapter member
    App->>Unit: begin()
    Note over Unit: Initializes hardware<br/>Configures sensor
    
    Loop->>Unit: update()
    Note over Unit: Reads sensor via _adapter<br/>Updates _data members
    Loop->>Unit: Check updated() flag
    alt Data Available
        Loop->>Unit: Access measurement methods<br/>(co2(), temperature(), humidity())
    end
```

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42]()

### Code Structure

The Component-Only Pattern follows this structure in [examples/Basic/ComponentOnly/main/ComponentOnly.cpp]():

**Global Scope:**
```cpp
m5::unit::UnitCO2 unit;  // Unit instance only, no manager (line 14)
```

**setup() Function ([lines 16-31]()):**
1. `M5.begin()` - Initialize M5Stack device
2. `M5.getPin()` - Retrieve SDA/SCL pin numbers
3. `Wire.begin(sda, scl, 400000U)` - Initialize I2C bus
4. `unit.assign(Wire)` - Directly assign Wire adapter to unit
5. `unit.begin()` - Initialize unit hardware

**loop() Function ([lines 33-41]()):**
1. `M5.update()` - Update M5Stack system state
2. `unit.update()` - Manually update unit (not via manager)
3. `if (unit.updated())` - Check if new data is available
4. Access measurement methods: `unit.co2()`, `unit.temperature()`, `unit.humidity()`

### Comparison with Simple Pattern

```mermaid
graph LR
    subgraph "Simple Pattern Flow"
        direction TB
        S1["Units.add(unit, Wire)"]
        S2["Units.begin()"]
        S3["Units.update()"]
        S4["unit.updated()"]
        
        S1 --> S2 --> S3 --> S4
    end
    
    subgraph "Component-Only Flow"
        direction TB
        C1["unit.assign(Wire)"]
        C2["unit.begin()"]
        C3["unit.update()"]
        C4["unit.updated()"]
        
        C1 --> C2 --> C3 --> C4
    end
```

### When to Use

- Single-unit applications where manager overhead is unnecessary
- Memory-constrained environments
- Applications requiring explicit control over update timing
- Direct integration with custom application architectures

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp]()

---

## Self-Update Pattern (Async Updates)

The Self-Update Pattern offloads sensor polling to a dedicated FreeRTOS task, preventing blocking in the main loop. The `component_config().self_update` flag signals the manager to skip updates for this component in `Units.update()`.

### Characteristics

- Async updates via FreeRTOS task created with `xTaskCreateUniversal()`
- `component_config().self_update = true` prevents manager interference
- Non-blocking main loop
- Higher update frequencies (e.g., 1ms intervals)
- Suitable for real-time sensor requirements

### Typical Workflow

```mermaid
sequenceDiagram
    participant App as "Application setup()"
    participant Config as "component_config()"
    participant Units as "UnitUnified Units"
    participant Task as "update_task()"
    participant Unit as "UnitCO2 unit"
    participant Loop as "Application loop()"
    
    App->>Config: self_update = true
    Note over Config: Sets ComponentConfig::self_update flag
    App->>Units: add(unit, Wire)
    App->>Units: begin()
    App->>Task: xTaskCreateUniversal(update_task)
    Note over Task: Creates FreeRTOS task on APP_CPU_NUM
    
    par Main Loop
        Loop->>Units: update()
        Note over Units,Unit: Skips unit with self_update=true
        Loop->>Unit: Check updated() flag
        Loop->>Unit: Read data if available
    and Update Task
        Task->>Unit: update()
        Note over Unit: Reads sensor continuously<br/>Every 1ms
        Task->>Task: delay(1)
        Task->>Unit: update()
    end
```

**Sources:** [examples/Basic/SelfUpdate/main/SelfUpdate.cpp:1-64]()

### Code Structure

The Self-Update Pattern adds configuration and task creation to the Simple Pattern in [examples/Basic/SelfUpdate/main/SelfUpdate.cpp]():

**Task Function ([lines 16-27]()):**
```cpp
void update_task(void*) {
    for (;;) {
        unit.update();  // Explicit update call
        if (unit.updated()) {
            // Access data and log
            M5_LOGI("CO2:%u Temp:%f Hum:%f", ...);
        }
        m5::utility::delay(1);  // 1ms interval
    }
}
```

**setup() Function ([lines 29-55]()):**
1. Configure self-update mode ([lines 38-40]()):
   ```cpp
   auto ccfg = unit.component_config();
   ccfg.self_update = true;
   unit.component_config(ccfg);
   ```
2. Register with manager: `Units.add(unit, Wire)`
3. Initialize: `Units.begin()`
4. Create task ([lines 49-54]()):
   ```cpp
   xTaskCreateUniversal(update_task, "update_task", 8192, nullptr, 1, nullptr, APP_CPU_NUM);
   ```

**loop() Function ([lines 57-63]()):**
- `Units.update()` is called but skips `unit` due to `self_update` flag
- Application checks `unit.updated()` and reads data when available

### Configuration Details

The `ComponentConfig` structure controls update behavior:

```mermaid
classDiagram
    class ComponentConfig {
        +bool self_update
        +uint16_t stored_size
    }
    
    class Component {
        +component_config() ComponentConfig
        +component_config(ComponentConfig)
        -ComponentConfig _cfg
    }
    
    class UnitUnified {
        +update()
    }
    
    Component --> ComponentConfig : contains
    UnitUnified --> Component : calls update() if !self_update
    
    note for Component "Access via:\nauto ccfg = unit.component_config();\nccfg.self_update = true;\nunit.component_config(ccfg);"
```

### When to Use

- Real-time sensor monitoring (e.g., heart rate, high-speed ADC)
- Applications where main loop must remain responsive
- Sensors requiring frequent polling (>100 Hz)
- When update timing must be decoupled from main loop execution

**Sources:** [examples/Basic/SelfUpdate/main/SelfUpdate.cpp]()

---

## Multiple Units Demo (Complex Multi-Unit)

The Multiple Units Demo demonstrates the most advanced pattern: multiple units connected through a hub (UnitPaHub2), each with dedicated update tasks, synchronized I2C access via semaphores, and UI rendering.

### Architecture Overview

```mermaid
graph TB
    subgraph "Hardware Topology"
        direction LR
        Core["M5Stack Core<br/>━━━━━━━━━━━━<br/>Wire (I2C)"]
        Hub["UnitPaHub2<br/>━━━━━━━━━━━━<br/>Address: 0x71<br/>8 channels"]
        
        V["UnitVmeter<br/>Channel 0<br/>ADS1115"]
        T["UnitTVOC<br/>Channel 1<br/>SGP30"]
        E["UnitENV3<br/>Channel 2<br/>SHT30+QMP6988"]
        H["UnitHEART<br/>Channel 3<br/>MAX30100"]
        
        Core --> Hub
        Hub --> V
        Hub --> T
        Hub --> E
        Hub --> H
    end
    
    subgraph "Software Architecture"
        direction TB
        Units["UnitUnified Units"]
        PaHub["unitPaHub instance"]
        
        Vmeter["unitVmeter<br/>self_update=true<br/>stored_size=64"]
        TVOC["unitTVOC<br/>self_update=true<br/>stored_size=10"]
        SHT30["unitSHT30<br/>self_update=true<br/>stored_size=10"]
        QMP["unitQMP6988<br/>self_update=true<br/>stored_size=16"]
        Heart["unitHeart<br/>self_update=true<br/>stored_size=160"]
        
        Units --> PaHub
        PaHub --> Vmeter
        PaHub --> TVOC
        TVOC -.child of.-> E
        SHT30 -.child of.-> E
        QMP -.child of.-> E
        PaHub --> H
    end
    
    subgraph "FreeRTOS Tasks"
        TV["update_vmeter<br/>━━━━━━━━━━━━<br/>Priority: 2<br/>Stack: 8192"]
        TT["update_tvoc<br/>━━━━━━━━━━━━<br/>Priority: 1<br/>Stack: 8192"]
        TS["update_sht30<br/>━━━━━━━━━━━━<br/>Priority: 1<br/>Stack: 8192"]
        TQ["update_qmp6988<br/>━━━━━━━━━━━━<br/>Priority: 1<br/>Stack: 8192"]
        TH["update_heart<br/>━━━━━━━━━━━━<br/>Priority: 1<br/>Stack: 8192"]
        
        Sem["_updateLock<br/>SemaphoreHandle_t<br/>━━━━━━━━━━━━<br/>Protects I2C access"]
        
        TV --> Sem
        TT --> Sem
        TS --> Sem
        TQ --> Sem
        TH --> Sem
    end
    
    subgraph "UI Layer"
        direction LR
        UI_V["UnitVmeterSmallUI"]
        UI_T["UnitTVOCSmallUI"]
        UI_E["UnitENV3SmallUI"]
        UI_H["UnitHEARTSmallUI"]
    end
    
    Vmeter -.data.-> UI_V
    TVOC -.data.-> UI_T
    SHT30 -.data.-> UI_E
    QMP -.data.-> UI_E
    Heart -.data.-> UI_H
```

**Sources:** [examples/demo/MultipleUnits/main/MultipleUnits.cpp:1-432]()

### Parent-Child Hierarchy Setup

The demo establishes a complex parent-child hierarchy in [examples/demo/MultipleUnits/main/MultipleUnits.cpp]():

**Global Instances ([lines 44-52]()):**
```cpp
UnitUnified Units;
UnitPaHub2 unitPaHub{0x71};  // Parent hub
UnitVmeter unitVmeter;       // Channel 0
UnitTVOC unitTVOC;           // Channel 1
UnitENV3 unitENV3;           // Channel 2 (contains SHT30 and QMP6988 children)
UnitHEART unitHeart;         // Channel 3

auto& unitSHT30 = unitENV3.sht30;      // Child sensor reference
auto& unitQMP6988 = unitENV3.qmp6988;  // Child sensor reference
```

**Registration ([lines 361-373]()):**
```cpp
unitPaHub.add(unitVmeter, 0)   // Attach to hub channel 0
unitPaHub.add(unitTVOC, 1)     // Attach to hub channel 1
unitPaHub.add(unitENV3, 2)     // Attach to hub channel 2 (has 2 children)
unitPaHub.add(unitHeart, 3)    // Attach to hub channel 3
Units.add(unitPaHub, Wire)     // Register hub with manager
Units.begin()                   // Recursively initialize all
```

### Synchronization Strategy

Multiple tasks access the shared I2C bus, requiring synchronization via a binary semaphore:

```mermaid
sequenceDiagram
    participant T1 as "Task: update_vmeter"
    participant T2 as "Task: update_tvoc"
    participant Sem as "_updateLock (Semaphore)"
    participant Wire as "Wire (I2C Bus)"
    participant Unit as "Unit Instance"
    
    Note over Sem: Created in setup() line 386
    
    par Task 1 Execution
        T1->>Sem: xSemaphoreTake(portMAX_DELAY)
        Note over Sem: Acquired by Task 1
        T1->>Unit: update()
        Unit->>Wire: I2C transaction
        Wire-->>Unit: Data
        T1->>Sem: xSemaphoreGive()
        Note over Sem: Released
    and Task 2 Execution
        T2->>Sem: xSemaphoreTake(portMAX_DELAY)
        Note over Sem: Task 2 blocks, waiting for Task 1
        Note over T2: Waiting...
        T2->>Unit: update()
        Unit->>Wire: I2C transaction
        Wire-->>Unit: Data
        T2->>Sem: xSemaphoreGive()
    end
```

**Sources:** [examples/demo/MultipleUnits/main/MultipleUnits.cpp:59-60](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp:386-387]()

### Task Implementation Pattern

Each sensor has a dedicated task following this pattern (example from `update_vmeter` [lines 130-165]()):

```cpp
void update_vmeter(void*) {
    static uint32_t fcnt{}, mps{}, mcnt{};
    static unsigned long start_at{};

    for (;;) {
        // Exclusive I2C access control
        xSemaphoreTake(_updateLock, portMAX_DELAY);
        unitVmeter.update();
        xSemaphoreGive(_updateLock);

        // Transfer data to UI if available and unlocked
        if (!unitVmeter.empty()) {
            if (vmeterSmallUI.lock(ui_take_wait)) {
                mcnt += unitVmeter.available();
                while (unitVmeter.available()) {
                    vmeterSmallUI.push_back(unitVmeter.voltage());
                    unitVmeter.discard();  // Remove oldest data
                }
                vmeterSmallUI.unlock();
            }
        }
        
        m5::utility::delay(1);  // 1ms task interval
        
        // Performance monitoring
        ++fcnt;
        auto now = m5::utility::millis();
        if (now >= start_at + 1000) {
            mps = fcnt;
            M5_LOGD("Vmeter:%u (%u)", mps, mcnt);
            fcnt = mcnt = 0;
            start_at = now;
        }
    }
}
```

Similar tasks exist for other sensors:
- `update_tvoc` ([lines 168-216]()) - Includes SGP30 initialization delay
- `update_sht30` ([lines 219-253]()) - ENV3's temperature/humidity sensor
- `update_qmp6988` ([lines 256-290]()) - ENV3's pressure sensor  
- `update_heart` ([lines 293-328]()) - Heart rate/SpO2 sensor

### Component Configuration

Each unit is configured with appropriate circular buffer sizes in `prepare()` function ([lines 62-127]()):

| Unit | stored_size | Update Rate | Notes |
|------|-------------|-------------|-------|
| UnitVmeter | 64 | 64 mps | ADS1115 ADC sampling ([lines 66-76]()) |
| UnitTVOC | 10 | 10 mps | SGP30 interval=100ms ([lines 78-88]()) |
| UnitSHT30 | 10 | 10 mps | Temperature/humidity ([lines 90-100]()) |
| UnitQMP6988 | 16 | ~16 mps | Pressure with 50ms standby ([lines 101-112]()) |
| UnitHEART | 160 | 100 Hz | MAX30100 sampling rate ([lines 114-119]()) |

**Configuration Example (UnitVmeter [lines 65-76]()):**
```cpp
auto ccfg = unitVmeter.component_config();
ccfg.self_update = true;  // Disable manager updates
ccfg.stored_size = 64;    // Circular buffer capacity
unitVmeter.component_config(ccfg);

auto cfg = unitVmeter.config();
cfg.rate = m5::unit::ads111x::Sampling::Rate64;  // 64 samples/sec
unitVmeter.config(cfg);
```

### Task Creation

Tasks are created in `setup()` [lines 388-392]() with CPU affinity:

```cpp
_updateLock = xSemaphoreCreateBinary();
xSemaphoreGive(_updateLock);
xTaskCreateUniversal(update_vmeter, "vmeter", 8192, nullptr, 2, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_tvoc, "tvoc", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_sht30, "sht30", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_qmp6988, "qmp6988", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
xTaskCreateUniversal(update_heart, "heart", 8192, nullptr, 1, nullptr, PRO_CPU_NUM);
```

**Task Parameters:**
- Stack size: 8192 bytes for all tasks
- Priority: 2 for vmeter (highest), 1 for others
- CPU affinity: PRO_CPU_NUM (CPU 0) for all tasks
- No parameters passed, access global instances

### Main Loop Behavior

The main loop ([lines 395-432]()) focuses entirely on UI rendering, as sensor updates occur in tasks:

```cpp
void loop() {
    M5.update();
    
    // Units.update() is NOT needed - sensors update themselves
    
    // Update UI components
    tvocSmallUI.update();
    vmeterSmallUI.update();
    heartSmallUI.update();
    env3SmallUI.update();
    
    // Render to LCD using sprite double-buffering
    static uint32_t current{};
    int32_t offset{};
    uint32_t cnt{SPLIT_NUM};
    while (cnt--) {
        auto& spr = strips[current];
        spr.clear();
        drawUI(spr, 0, offset);
        spr.pushSprite(&lcd, 0, -offset);
        current ^= 1;
        offset -= strip_height;
    }
}
```

### Data Flow Summary

```mermaid
flowchart LR
    subgraph "Sensor Tasks (FreeRTOS)"
        T1["update_vmeter"]
        T2["update_tvoc"]
        T3["update_sht30"]
        T4["update_qmp6988"]
        T5["update_heart"]
    end
    
    subgraph "Synchronization"
        SEM["_updateLock<br/>Semaphore"]
    end
    
    subgraph "Unit Components"
        U1["unitVmeter<br/>CircularBuffer"]
        U2["unitTVOC<br/>CircularBuffer"]
        U3["unitSHT30<br/>CircularBuffer"]
        U4["unitQMP6988<br/>CircularBuffer"]
        U5["unitHeart<br/>CircularBuffer"]
    end
    
    subgraph "UI Layer (main loop)"
        UI1["vmeterSmallUI<br/>Mutex protected"]
        UI2["tvocSmallUI<br/>Mutex protected"]
        UI3["env3SmallUI<br/>Mutex protected"]
        UI4["heartSmallUI<br/>Mutex protected"]
        LCD["M5.Display<br/>Sprite rendering"]
    end
    
    T1 --> SEM
    T2 --> SEM
    T3 --> SEM
    T4 --> SEM
    T5 --> SEM
    
    SEM --> U1
    SEM --> U2
    SEM --> U3
    SEM --> U4
    SEM --> U5
    
    U1 --> UI1
    U2 --> UI2
    U3 --> UI3
    U4 --> UI3
    U5 --> UI4
    
    UI1 --> LCD
    UI2 --> LCD
    UI3 --> LCD
    UI4 --> LCD
```

### When to Use

- Complex multi-sensor systems with 4+ units
- Hub topology with channel-based multiplexing
- Real-time UI updates alongside sensor polling
- Applications requiring maximum throughput from multiple sensors
- Systems where sensor update rates differ significantly
- Production-grade applications needing robust synchronization

**Sources:** [examples/demo/MultipleUnits/main/MultipleUnits.cpp]()

---

## Pattern Comparison Table

| Aspect | Simple | Component-Only | Self-Update | Multiple Units |
|--------|--------|----------------|-------------|----------------|
| **Manager** | `UnitUnified` | None | `UnitUnified` | `UnitUnified` |
| **Update Call** | `Units.update()` | `unit.update()` | Task calls `unit.update()` | Per-unit tasks call `update()` |
| **Threading** | Single | Single | Multi (1 task) | Multi (N tasks) |
| **Complexity** | Low | Lowest | Medium | High |
| **Setup Lines** | ~15 | ~10 | ~20 | ~100+ |
| **I2C Sync** | Not needed | Not needed | Not typically needed | Semaphore required |
| **Max Update Rate** | Loop-limited (~10 Hz) | Loop-limited (~10 Hz) | 1000 Hz+ | Per-unit 100-1000 Hz |
| **Memory Overhead** | Medium | Lowest | Medium-High | High |
| **Use Case** | General purpose | Single unit | Real-time single unit | Complex multi-sensor |
| **Example File** | Simple.cpp | ComponentOnly.cpp | SelfUpdate.cpp | MultipleUnits.cpp |

**Sources:** [examples/Basic/Simple/main/Simple.cpp](), [examples/Basic/ComponentOnly/main/ComponentOnly.cpp](), [examples/Basic/SelfUpdate/main/SelfUpdate.cpp](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp]()

---

## Pattern Selection Guidelines

### Start with Simple Pattern if:
- Learning the library
- Prototyping or proof-of-concept
- Update rate < 10 Hz is acceptable
- Managing 1-5 units
- No real-time requirements

### Use Component-Only Pattern if:
- Single unit application
- Minimal memory footprint required
- No need for centralized management
- Direct integration with existing code

### Use Self-Update Pattern if:
- Real-time updates needed (>100 Hz)
- Single unit with high-frequency polling
- Main loop must remain responsive
- Decoupled update timing required

### Use Multiple Units Pattern if:
- Hub topology with 4+ units
- Each sensor needs different update rates
- UI rendering alongside data acquisition
- Maximum throughput from all sensors
- Production system requiring robustness

**Sources:** [examples/Basic/Simple/main/Simple.cpp](), [examples/Basic/ComponentOnly/main/ComponentOnly.cpp](), [examples/Basic/SelfUpdate/main/SelfUpdate.cpp](), [examples/demo/MultipleUnits/main/MultipleUnits.cpp]()
