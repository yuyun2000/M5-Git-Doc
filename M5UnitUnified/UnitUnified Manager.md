M5UnitUnified UnitUnified Manager

# UnitUnified Manager

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [src/M5UnitComponent.cpp](src/M5UnitComponent.cpp)
- [src/M5UnitComponent.hpp](src/M5UnitComponent.hpp)
- [src/M5UnitUnified.cpp](src/M5UnitUnified.cpp)
- [src/M5UnitUnified.hpp](src/M5UnitUnified.hpp)
- [src/m5_unit_component/adapter.hpp](src/m5_unit_component/adapter.hpp)
- [src/m5_unit_component/adapter_base.hpp](src/m5_unit_component/adapter_base.hpp)
- [src/m5_unit_component/adapter_gpio_v1.hpp](src/m5_unit_component/adapter_gpio_v1.hpp)
- [src/m5_unit_component/adapter_i2c.cpp](src/m5_unit_component/adapter_i2c.cpp)
- [src/m5_unit_component/types.hpp](src/m5_unit_component/types.hpp)

</details>



## Purpose and Scope

The `UnitUnified` manager class provides centralized lifecycle management for Component instances in the M5UnitUnified library. It handles component registration, adapter assignment, hierarchical organization, and coordinated initialization and updates. This page documents the manager's architecture, registration process, and lifecycle methods.

For information about the Component base class itself, see [Component System](#3.1). For practical usage patterns with the manager, see [Usage Patterns](#5).

**Sources:** [src/M5UnitUnified.hpp:1-131](), [src/M5UnitUnified.cpp:1-189]()

---

## Architecture Overview

The `UnitUnified` class manages a collection of `Component` instances and coordinates their lifecycle through registration, initialization, and periodic updates.

```mermaid
graph TB
    subgraph "UnitUnified Manager"
        MANAGER["UnitUnified<br/>━━━━━━━━━━━━━━━<br/>_units: vector&lt;Component*&gt;<br/>_registerCount: static uint32_t"]
    end
    
    subgraph "Registration Methods"
        ADD_I2C["add(Component&, TwoWire&)"]
        ADD_BUS["add(Component&, Bus*)"]
        ADD_GPIO["add(Component&, rx, tx)"]
        ADD_UART["add(Component&, HardwareSerial&)"]
        ADD_SPI["add(Component&, SPIClass&, SPISettings&)"]
    end
    
    subgraph "Lifecycle Methods"
        BEGIN["begin()<br/>Calls Component::begin()<br/>on all registered units"]
        UPDATE["update(force=false)<br/>Calls Component::update()<br/>on non-self-updating units"]
        DEBUG["debugInfo()<br/>Returns formatted hierarchy"]
    end
    
    subgraph "Managed Components"
        COMP1["Component A<br/>_manager = this<br/>_order = 1<br/>_adapter shared_ptr"]
        COMP2["Component B<br/>_manager = this<br/>_order = 2<br/>_adapter shared_ptr"]
        COMP3["Component C (Parent)<br/>_manager = this<br/>_order = 3"]
        COMP4["Component D (Child)<br/>_manager = this<br/>_order = 4<br/>shares parent adapter"]
    end
    
    ADD_I2C --> MANAGER
    ADD_BUS --> MANAGER
    ADD_GPIO --> MANAGER
    ADD_UART --> MANAGER
    ADD_SPI --> MANAGER
    
    MANAGER --> BEGIN
    MANAGER --> UPDATE
    MANAGER --> DEBUG
    
    MANAGER --> COMP1
    MANAGER --> COMP2
    MANAGER --> COMP3
    COMP3 --> COMP4
    
    MANAGER -.stores pointers.-> COMP1
    MANAGER -.stores pointers.-> COMP2
    MANAGER -.stores pointers.-> COMP3
    MANAGER -.stores pointers.-> COMP4
```

**Key Characteristics:**

| Property | Description |
|----------|-------------|
| Container Type | `std::vector<Component*>` in `_units` field |
| Registration Order | Tracked via static `_registerCount`, stored in each Component's `_order` field |
| Ownership | Non-owning: stores raw pointers, Components own themselves |
| Hierarchy Support | Recursively registers children via `add_children()` |
| Friend Access | Declared as friend in Component class to access private members |

**Sources:** [src/M5UnitUnified.hpp:45-126](), [src/M5UnitUnified.cpp:16-141]()

---

## Registration Process

### add() Method Overloads

`UnitUnified` provides five overloaded `add()` methods corresponding to different communication protocols. Each method assigns the appropriate adapter type to the component.

| Method Signature | Adapter Type | Use Case |
|------------------|--------------|----------|
| `add(Component& u, TwoWire& wire)` | `AdapterI2C` (WireImpl) | Arduino Wire library I2C communication |
| `add(Component& u, Bus* bus)` | `AdapterI2C` (BusImpl) | M5HAL bus-based I2C communication |
| `add(Component& u, int8_t rx, int8_t tx)` | `AdapterGPIO` | GPIO pin-based communication (RMT, digital/analog I/O) |
| `add(Component& u, HardwareSerial& serial)` | `AdapterUART` | UART serial communication |
| `add(Component& u, SPIClass& spi, SPISettings& settings)` | `AdapterSPI` | SPI communication |

**Sources:** [src/M5UnitUnified.hpp:69-107](), [src/M5UnitUnified.cpp:18-115]()

---

### Registration Flow

The registration process follows a consistent pattern across all `add()` method overloads:

```mermaid
sequenceDiagram
    participant App as "Application Code"
    participant UM as "UnitUnified"
    participant Comp as "Component"
    participant Adapt as "Adapter"
    
    App->>UM: add(component, wire/gpio/uart/spi)
    
    UM->>Comp: isRegistered()?
    Comp-->>UM: false
    
    Note over UM: Validation passed
    
    UM->>Comp: _manager = this
    UM->>Comp: assign(wire/gpio/uart/spi)
    
    Comp->>Adapt: Create AdapterI2C/GPIO/UART/SPI
    Comp->>Comp: _adapter = shared_ptr<Adapter>
    Adapt-->>Comp: success
    Comp-->>UM: true
    
    UM->>UM: _registerCount++
    UM->>Comp: _order = _registerCount
    UM->>UM: _units.emplace_back(&component)
    
    UM->>UM: add_children(component)
    
    Note over UM: Recursively register children
    
    UM-->>App: true (success)
```

**Registration Steps:**

1. **Validation**: Check if component is already registered via `isRegistered()` [src/M5UnitComponent.hpp:149-152]()
2. **Manager Assignment**: Set component's `_manager` pointer to `this` [src/M5UnitUnified.cpp:31,50,69,88,107]()
3. **Adapter Assignment**: Call component's `assign()` method with appropriate parameters [src/M5UnitUnified.cpp:32,51,70,89,108]()
4. **Order Assignment**: Increment static `_registerCount` and assign to component's `_order` field [src/M5UnitUnified.cpp:33,52,71,90,109]()
5. **Storage**: Add component pointer to `_units` vector [src/M5UnitUnified.cpp:34,53,72,91,110]()
6. **Child Registration**: Recursively register children via `add_children()` [src/M5UnitUnified.cpp:35,54,73,92,111]()

**Sources:** [src/M5UnitUnified.cpp:18-115](), [src/M5UnitComponent.hpp:149-152]()

---

### Child Registration

The `add_children()` method recursively registers all children in the component hierarchy. This is critical for hub units like `UnitPaHub` that manage multiple child devices.

```mermaid
graph TD
    START["add_children(parent)"]
    ITER["it = parent.childBegin()"]
    CHECK{"it != childEnd()?"}
    
    GET_CH["ch = it->channel()"]
    VALIDATE{"it->isRegistered()?"}
    
    SET_MGR["it->_manager = this"]
    ENSURE["it->_adapter = parent.ensure_adapter(ch)"]
    INCR_ORDER["it->_order = ++_registerCount"]
    ADD_VEC["_units.emplace_back(&*it)"]
    
    RECURSE["add_children(*it)"]
    
    NEXT["++it"]
    
    SUCCESS["return true"]
    FAIL["return false"]
    
    START --> ITER
    ITER --> CHECK
    CHECK -->|Yes| GET_CH
    CHECK -->|No| SUCCESS
    
    GET_CH --> VALIDATE
    VALIDATE -->|Already registered| FAIL
    VALIDATE -->|Not registered| SET_MGR
    
    SET_MGR --> ENSURE
    ENSURE --> INCR_ORDER
    INCR_ORDER --> ADD_VEC
    ADD_VEC --> RECURSE
    RECURSE --> NEXT
    NEXT --> CHECK
```

**Key Mechanism - Adapter Sharing:**

Child components share their parent's adapter via the `ensure_adapter()` virtual method:

- Parent calls `ensure_adapter(channel)` which returns `_adapter` by default [src/M5UnitComponent.hpp:526-529]()
- Hub units override this to provide channel-specific adapters
- The shared_ptr reference count increases for each child using the parent's adapter [src/M5UnitUnified.cpp:130-131]()

**Sources:** [src/M5UnitUnified.cpp:117-141](), [src/M5UnitComponent.hpp:526-529]()

---

## Lifecycle Management

### begin() Method

The `begin()` method initializes all registered components in registration order.

```cpp
bool UnitUnified::begin()
{
    return !std::any_of(_units.begin(), _units.end(), [](Component* c) {
        M5_LIB_LOGV("Try begin:%s", c->deviceName());
        bool ret = c->_begun = c->begin();
        if (!ret) {
            M5_LIB_LOGE("Failed to begin: %s", c->debugInfo().c_str());
        }
        return !ret;
    });
}
```

**Behavior:**

- Iterates through `_units` vector in order
- Calls `Component::begin()` on each component
- Sets component's `_begun` flag to track initialization status
- Returns `false` if any component fails to initialize (stops iteration)
- Returns `true` only if all components initialize successfully

**Sources:** [src/M5UnitUnified.cpp:143-153]()

---

### update() Method

The `update()` method performs centralized periodic updates on all registered components.

```cpp
void UnitUnified::update(const bool force)
{
    // Order of registration
    for (auto&& u : _units) {
        if (!u->_component_cfg.self_update && u->_begun) {
            u->update(force);
        }
    }
}
```

**Update Strategy:**

| Condition | Action |
|-----------|--------|
| `self_update == false` | UnitUnified calls `Component::update()` |
| `self_update == true` | Component updates itself (typically from FreeRTOS task) |
| `_begun == false` | Component is skipped (not initialized) |

**Update Patterns:**

```mermaid
graph LR
    subgraph "Managed Update (self_update=false)"
        APP1["Application loop()"]
        UM1["UnitUnified.update()"]
        COMP1["Component.update()"]
        
        APP1 --> UM1
        UM1 --> COMP1
    end
    
    subgraph "Self Update (self_update=true)"
        APP2["Application loop()"]
        TASK2["FreeRTOS Task"]
        COMP2["Component.update()"]
        
        APP2 -.skips.-> COMP2
        TASK2 --> COMP2
    end
```

For detailed examples of self-update patterns, see [Self-Update Pattern](#5.3).

**Sources:** [src/M5UnitUnified.cpp:155-163](), [src/M5UnitComponent.hpp:43-52]()

---

## Registration Order and Hierarchy

### Registration Order Tracking

The static `_registerCount` ensures globally unique, monotonically increasing order values:

```mermaid
graph LR
    REG1["Unit A registered<br/>_registerCount = 1<br/>A._order = 1"]
    REG2["Unit B registered<br/>_registerCount = 2<br/>B._order = 2"]
    REG3["Unit C registered<br/>_registerCount = 3<br/>C._order = 3"]
    REG4["Unit C Child 1<br/>_registerCount = 4<br/>Child1._order = 4"]
    REG5["Unit C Child 2<br/>_registerCount = 5<br/>Child2._order = 5"]
    
    REG1 --> REG2
    REG2 --> REG3
    REG3 --> REG4
    REG4 --> REG5
```

**Properties:**

- Static member ensures persistence across multiple `UnitUnified` instances (though typically only one exists)
- Order determines initialization and update sequence
- Children are registered immediately after their parent
- Order is retrievable via `Component::order()` method

**Sources:** [src/M5UnitUnified.cpp:16](), [src/M5UnitComponent.hpp:138-142]()

---

### Hierarchy Structure

The manager stores all components (parents and children) in a flat `_units` vector, but the component hierarchy is maintained through parent-child pointers:

| Component Field | Purpose |
|-----------------|---------|
| `_parent` | Pointer to parent component (null if top-level) |
| `_child` | Pointer to first child component |
| `_next` | Pointer to next sibling component |
| `_prev` | Pointer to previous sibling component |
| `_channel` | Channel number on parent (e.g., PaHub port 0-7) |

**Sources:** [src/M5UnitComponent.hpp:582-586](), [src/M5UnitComponent.cpp:100-122]()

---

## Debug Information

### debugInfo() Method

The `debugInfo()` method generates a hierarchical text representation of all registered components:

```cpp
std::string UnitUnified::debugInfo() const
{
    std::string s = m5::utility::formatString("\nM5UnitUnified: %zu units\n", _units.size());
    for (auto&& u : _units) {
        if (!u->hasParent()) {
            s += make_unit_info(u, 0);
        }
    }
    return m5::utility::trim(s);
}
```

**Output Format:**

```
M5UnitUnified: 5 units
[UnitPaHub2]:ID{0X00010005}:0xABCDEF01:2 ADDR:70 CH:-1 parent:0 children:2/8
    [UnitVmeter]:ID{0X00020003}:0xABCDEF02:2 ADDR:49 CH:0 parent:1 children:0/0
    [UnitENV3]:ID{0X00030001}:0xABCDEF02:2 ADDR:44 CH:1 parent:1 children:0/0
[UnitCO2]:ID{0X00040002}:0xABCDEF03:1 ADDR:61 CH:-1 parent:0 children:0/0
```

**Field Descriptions:**

| Field | Description | Example |
|-------|-------------|---------|
| Device Name | Component class name | `[UnitPaHub2]` |
| ID | Unique identifier (uid) | `ID{0X00010005}` |
| Adapter Info | Adapter pointer and reference count | `0xABCDEF01:2` |
| ADDR | I2C address (hex) | `ADDR:70` |
| CH | Channel on parent (-1 if none) | `CH:0` |
| parent | Has parent? (0/1) | `parent:1` |
| children | Current/max children | `children:2/8` |

**Recursive Formatting:**

The `make_unit_info()` helper method traverses the hierarchy recursively, indenting children by 4 spaces per level:

```cpp
std::string UnitUnified::make_unit_info(const Component* u, const uint8_t indent) const
{
    std::string s = m5::utility::formatString("%*c%s\n", indent * 4, ' ', u->debugInfo().c_str());
    if (u->hasChildren()) {
        s += make_unit_info(u->_child, indent + 1);
    }
    u = u->_next;
    return u ? s += make_unit_info(u, indent) : s;
}
```

**Sources:** [src/M5UnitUnified.cpp:165-185](), [src/M5UnitComponent.cpp:385-404]()

---

## Integration with Component System

### Mutual Access Pattern

`UnitUnified` and `Component` have a bidirectional relationship:

```mermaid
classDiagram
    class UnitUnified {
        -vector~Component*~ _units
        -static uint32_t _registerCount
        +add(Component&, ...)
        +begin() bool
        +update(bool force)
        +debugInfo() string
        -add_children(Component&) bool
    }
    
    class Component {
        -UnitUnified* _manager
        -uint32_t _order
        -int16_t _channel
        -Component* _parent
        -Component* _child
        -Component* _next
        -Component* _prev
        +isRegistered() bool
        +order() uint32_t
        +channel() int16_t
    }
    
    UnitUnified --> Component : manages
    Component --> UnitUnified : "_manager pointer"
    
    UnitUnified ..> Component : "friend class access"
```

**Friend Class Declaration:**

The `Component` class declares `UnitUnified` as a friend to allow direct access to private members during registration:

```cpp
class Component {
    // ...
private:
    UnitUnified* _manager{};
    uint32_t _order{};
    // ...
    friend class UnitUnified;
};
```

This enables `UnitUnified` to directly set `_manager`, `_order`, `_adapter`, and access hierarchy pointers without requiring public setters.

**Sources:** [src/M5UnitComponent.hpp:572-588](), [src/M5UnitUnified.cpp:31,50,69,88,107,129-132]()

---

## Summary

The `UnitUnified` manager provides:

1. **Centralized Registration**: Single point of registration for all component types via overloaded `add()` methods
2. **Adapter Assignment**: Automatic creation and assignment of appropriate adapters based on communication method
3. **Hierarchy Management**: Recursive registration of parent-child relationships with adapter sharing
4. **Order Tracking**: Global registration order for deterministic initialization and update sequences
5. **Lifecycle Coordination**: Centralized `begin()` and `update()` calls across all managed components
6. **Debug Support**: Hierarchical debug output showing component relationships and adapter details

**Sources:** [src/M5UnitUnified.hpp:1-131](), [src/M5UnitUnified.cpp:1-189]()
