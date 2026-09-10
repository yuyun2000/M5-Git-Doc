M5UnitUnified Component-Only Pattern

# Component-Only Pattern

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [examples/Basic/ComponentOnly/ComponentOnly.ino](examples/Basic/ComponentOnly/ComponentOnly.ino)
- [examples/Basic/ComponentOnly/main/ComponentOnly.cpp](examples/Basic/ComponentOnly/main/ComponentOnly.cpp)
- [examples/Basic/SelfUpdate/SelfUpdate.ino](examples/Basic/SelfUpdate/SelfUpdate.ino)
- [examples/Basic/SelfUpdate/main/SelfUpdate.cpp](examples/Basic/SelfUpdate/main/SelfUpdate.cpp)
- [examples/Basic/Simple/Simple.ino](examples/Basic/Simple/Simple.ino)
- [examples/Basic/Simple/main/Simple.cpp](examples/Basic/Simple/main/Simple.cpp)

</details>



## Purpose and Scope

The Component-Only pattern enables direct usage of unit components without the `UnitUnified` manager. This pattern provides maximum control and minimal overhead by eliminating the manager layer and requiring explicit lifecycle management by the application.

This page documents direct component usage via `assign()` and manual `update()` calls. For centralized management of multiple units, see [Simple Pattern](#5.1). For asynchronous updates, see [Self-Update Pattern](#5.3).

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42]()

---

## Pattern Overview

The Component-Only pattern removes the `UnitUnified` manager from the application architecture, allowing direct interaction with unit components. This approach is suitable for single-unit applications or scenarios requiring fine-grained control over component lifecycle.

### Component-Only vs Simple Pattern Comparison

```mermaid
graph TB
    subgraph Simple["Simple Pattern (with UnitUnified)"]
        A1["Application Code"]
        A2["UnitUnified Manager"]
        A3["Component Instance"]
        A4["Adapter"]
        
        A1 -->|"Units.add()"| A2
        A1 -->|"Units.begin()"| A2
        A1 -->|"Units.update()"| A2
        A2 -->|"manages"| A3
        A3 -->|"uses"| A4
    end
    
    subgraph ComponentOnly["Component-Only Pattern"]
        B1["Application Code"]
        B3["Component Instance"]
        B4["Adapter"]
        
        B1 -->|"unit.assign()"| B3
        B1 -->|"unit.begin()"| B3
        B1 -->|"unit.update()"| B3
        B3 -->|"uses"| B4
    end
```

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42](), [examples/Basic/Simple/main/Simple.cpp:1-43]()

### Key Differences Table

| Aspect | Simple Pattern | Component-Only Pattern |
|--------|---------------|------------------------|
| Manager Instance | `UnitUnified Units` required | No manager needed |
| Adapter Assignment | `Units.add(unit, Wire)` | `unit.assign(Wire)` |
| Initialization | `Units.begin()` | `unit.begin()` |
| Update Call | `Units.update()` | `unit.update()` |
| Multi-Unit Support | Built-in via manager | Manual coordination required |
| Memory Overhead | Manager + component | Component only |
| Code Complexity | Lower (managed) | Higher (manual) |

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:26-36](), [examples/Basic/Simple/main/Simple.cpp:27-37]()

---

## Implementation Structure

### Setup Phase

The Component-Only pattern requires explicit adapter assignment and initialization. The application directly calls component methods without manager intermediation.

```mermaid
sequenceDiagram
    participant App as "Application"
    participant M5 as "M5.begin()"
    participant Wire as "Wire"
    participant Unit as "UnitCO2 unit"
    participant Adapter as "AdapterI2C"
    
    App->>M5: M5.begin()
    App->>M5: M5.getPin(port_a_sda/scl)
    App->>Wire: Wire.begin(sda, scl, 400kHz)
    App->>Unit: unit.assign(Wire)
    Unit->>Adapter: create WireImpl adapter
    Adapter-->>Unit: adapter stored
    App->>Unit: unit.begin()
    Unit->>Adapter: begin() hardware init
    Adapter-->>Unit: success/failure
    Unit-->>App: begin() returns bool
```

**Key implementation at** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:16-30]():
- Line 23: Initialize I2C with `Wire.begin(sda, scl, frequency)`
- Line 26: Direct adapter assignment with `unit.assign(Wire)`
- Line 27: Direct initialization with `unit.begin()`
- No `UnitUnified` instance created or used

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:16-30]()

### Loop Phase

The application must explicitly call `unit.update()` in each iteration. The manager's centralized update mechanism is bypassed.

```mermaid
sequenceDiagram
    participant App as "Application loop()"
    participant M5 as "M5.update()"
    participant Unit as "unit"
    participant Adapter as "Adapter"
    participant HW as "Hardware (I2C/GPIO/etc)"
    
    loop "Every loop() iteration"
        App->>M5: M5.update()
        App->>Unit: unit.update()
        Unit->>Adapter: readWithTransaction()
        Adapter->>HW: I2C/GPIO operations
        HW-->>Adapter: raw data
        Adapter-->>Unit: parsed data
        Unit->>Unit: set _updated flag
        App->>Unit: unit.updated()
        Unit-->>App: bool (_updated flag)
        alt "if updated"
            App->>Unit: unit.co2() / temperature() / etc
            Unit-->>App: measurement data
        end
    end
```

**Key implementation at** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:34-40]():
- Line 36: Manual `unit.update()` call (not delegated to manager)
- Line 37: Check `unit.updated()` flag
- Lines 39: Access unit-specific measurements directly

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:34-40]()

---

## Component Lifecycle Without Manager

In the Component-Only pattern, the application assumes full responsibility for component lifecycle management. The state transitions occur through direct method calls rather than manager coordination.

```mermaid
stateDiagram-v2
    [*] --> Created: "UnitCO2 unit"
    
    Created --> Assigned: "unit.assign(Wire)"
    
    Assigned --> Initialized: "unit.begin()"
    Assigned --> Failed: "unit.begin() fails"
    
    Initialized --> Updating: "unit.update()"
    
    Updating --> DataReady: "update() success<br/>_updated = true"
    Updating --> NoData: "no new data<br/>_updated = false"
    
    DataReady --> DataConsumed: "unit.co2()<br/>unit.temperature()<br/>etc"
    
    DataConsumed --> Updating: "next loop iteration"
    NoData --> Updating: "next loop iteration"
    
    Failed --> [*]: "error handling"
    
    note right of Created
        Component instantiated
        No manager registration
        No adapter yet
    end note
    
    note right of Assigned
        Adapter created and stored
        Component ready for begin()
        No centralized tracking
    end note
    
    note right of Updating
        Application calls update()
        No batch updates
        No hierarchy coordination
    end note
```

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:14-40]()

---

## Code Entity Mapping

### Class and Method Structure

```mermaid
classDiagram
    class Application {
        +setup()
        +loop()
    }
    
    class UnitCO2 {
        -Adapter _adapter
        -bool _updated
        +assign(Wire) bool
        +begin() bool
        +update() void
        +updated() bool
        +co2() uint16_t
        +temperature() float
        +humidity() float
    }
    
    class Component {
        #shared_ptr~Adapter~ _adapter
        #bool _updated
        +assign(Wire/GPIO/UART/SPI) bool
        +begin() bool
        +update() void
        +updated() bool
    }
    
    class Adapter {
        <<interface>>
        +readWithTransaction()
        +writeWithTransaction()
    }
    
    class WireImpl {
        -TwoWire* _wire
        +readWithTransaction()
        +writeWithTransaction()
    }
    
    Application --> UnitCO2: "calls directly"
    UnitCO2 --|> Component: "inherits"
    Component --> Adapter: "owns via shared_ptr"
    WireImpl --|> Adapter: "implements"
    WireImpl --> TwoWire: "wraps Arduino Wire"
```

**Direct method calls in Component-Only pattern:**
- `assign()` creates and stores adapter - [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:26]()
- `begin()` initializes hardware - [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:27]()
- `update()` polls sensor - [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:36]()
- `updated()` checks data freshness - [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:37]()
- `co2()`, `temperature()`, `humidity()` access measurements - [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:39]()

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:14-40]()

---

## Use Cases and Applicability

### When to Use Component-Only Pattern

| Scenario | Rationale |
|----------|-----------|
| Single unit application | Manager overhead unnecessary for one component |
| Custom update timing | Need precise control over when updates occur |
| Memory constrained systems | Eliminate manager's memory footprint |
| Non-standard topologies | Complex parent-child relationships managed manually |
| Integration with existing code | Easier to integrate without architectural changes |

### When to Avoid

| Scenario | Better Alternative |
|----------|-------------------|
| Multiple units | [Simple Pattern](#5.1) for centralized management |
| Hub topologies | [Multiple Units Demo](#5.4) with proper hierarchy |
| Batch operations | Manager provides efficient batch updates |
| Standardized flow | Manager enforces consistent lifecycle |

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42]()

---

## Advantages and Limitations

### Advantages

```mermaid
graph LR
    subgraph "Component-Only Benefits"
        B1["Minimal<br/>Dependencies"]
        B2["Direct<br/>Control"]
        B3["Lower Memory<br/>Footprint"]
        B4["Explicit<br/>Lifecycle"]
        B5["Simple<br/>Architecture"]
        
        B1 --> B5
        B2 --> B5
        B3 --> B5
        B4 --> B5
    end
```

1. **Minimal Dependencies**: No `UnitUnified` class required in application
2. **Direct Control**: Application determines exact timing of all operations
3. **Lower Memory Footprint**: Manager instance and tracking structures eliminated
4. **Explicit Lifecycle**: No hidden state transitions or batch operations
5. **Simple Architecture**: Straightforward call chain from app to component

### Limitations

```mermaid
graph LR
    subgraph "Component-Only Limitations"
        L1["Manual<br/>Coordination"]
        L2["No Hierarchy<br/>Support"]
        L3["Repetitive<br/>Code"]
        L4["Error Handling<br/>Per Unit"]
        L5["Higher<br/>Complexity"]
        
        L1 --> L5
        L2 --> L5
        L3 --> L5
        L4 --> L5
    end
```

1. **Manual Coordination**: Application must orchestrate multiple units without manager help
2. **No Hierarchy Support**: Parent-child relationships (hubs) require custom implementation
3. **Repetitive Code**: Identical setup/update patterns duplicated for each unit
4. **Error Handling Per Unit**: Each unit's `begin()` and `update()` must be checked individually
5. **Scalability Issues**: Code complexity increases linearly with unit count

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42](), [examples/Basic/Simple/main/Simple.cpp:1-43]()

---

## Implementation Guidelines

### Setup Pattern

```mermaid
flowchart TD
    Start["setup()"] --> M5Begin["M5.begin()"]
    M5Begin --> GetPins["M5.getPin() for SDA/SCL"]
    GetPins --> WireBegin["Wire.begin(sda, scl, freq)"]
    WireBegin --> Assign["unit.assign(Wire)"]
    Assign --> CheckAssign{"assign() OK?"}
    CheckAssign -->|No| Error["Error handling"]
    CheckAssign -->|Yes| Begin["unit.begin()"]
    Begin --> CheckBegin{"begin() OK?"}
    CheckBegin -->|No| Error
    CheckBegin -->|Yes| Ready["Ready for loop()"]
    Error --> End["Display error / halt"]
    Ready --> End["Continue to loop()"]
```

**Implementation reference:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:16-30]()
- Always check return values from `assign()` and `begin()`
- Initialize I2C/GPIO/UART/SPI before calling `assign()`
- Use M5Unified pin mapping for device compatibility

### Update Pattern

```mermaid
flowchart TD
    LoopStart["loop()"] --> M5Update["M5.update()"]
    M5Update --> UnitUpdate["unit.update()"]
    UnitUpdate --> CheckUpdated{"unit.updated()?"}
    CheckUpdated -->|Yes| ReadData["Read measurements"]
    CheckUpdated -->|No| SkipData["Skip data access"]
    ReadData --> ProcessData["Process/log/display data"]
    ProcessData --> LoopEnd["End of iteration"]
    SkipData --> LoopEnd
```

**Implementation reference:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:34-40]()
- Call `update()` every loop iteration for responsive behavior
- Check `updated()` before accessing measurement methods
- Avoid unnecessary delays that reduce responsiveness

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:16-40]()

---

## Comparison with Other Patterns

### Pattern Selection Matrix

| Feature | Component-Only | Simple | Self-Update |
|---------|---------------|--------|-------------|
| Manager Required | No | Yes | Yes |
| Update Location | `loop()` | `loop()` | FreeRTOS task |
| Multi-Unit Support | Manual | Built-in | Built-in |
| Memory Usage | Lowest | Medium | Medium |
| Code Complexity | Medium | Lowest | Highest |
| Update Responsiveness | Good | Good | Excellent |
| Concurrency Support | Manual | No | Yes |

### Migration Between Patterns

**Component-Only → Simple:**
1. Add `UnitUnified Units` instance
2. Replace `unit.assign(Wire)` with `Units.add(unit, Wire)`
3. Replace `unit.begin()` with `Units.begin()`
4. Replace `unit.update()` with `Units.update()`

**Component-Only → Self-Update:**
1. Add `UnitUnified Units` instance
2. Set `unit.component_config().self_update = true`
3. Use `Units.add()` and `Units.begin()`
4. Create FreeRTOS task calling `unit.update()`
5. Remove `unit.update()` from `loop()`

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42](), [examples/Basic/Simple/main/Simple.cpp:1-43](), [examples/Basic/SelfUpdate/main/SelfUpdate.cpp:1-64]()

---

## Summary

The Component-Only pattern provides a lightweight alternative to the manager-based approach when working with single units or requiring maximum control. By eliminating the `UnitUnified` manager layer, applications gain direct access to component lifecycle methods (`assign()`, `begin()`, `update()`) at the cost of manual coordination.

**Key characteristics:**
- Direct method invocation without manager intermediation
- Explicit lifecycle management in application code
- Minimal memory footprint and dependencies
- Suitable for single-unit scenarios or custom architectures
- Requires manual error handling and coordination

**When component count increases or hub topologies are needed, consider migrating to [Simple Pattern](#5.1) or [Multiple Units Demo](#5.4) for better scalability.**

**Sources:** [examples/Basic/ComponentOnly/main/ComponentOnly.cpp:1-42]()
