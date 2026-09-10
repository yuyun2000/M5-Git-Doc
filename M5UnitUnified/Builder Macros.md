M5UnitUnified Builder Macros

# Builder Macros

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

This page documents the preprocessor macros that generate boilerplate code for classes derived from `m5::unit::Component` and `m5::unit::PeriodicMeasurementAdapter`. These macros automate the creation of required member declarations, virtual method overrides, and CRTP-specific implementations, reducing code duplication across the 40+ unit implementations in the library.

For information about the base classes these macros support, see [Component API](#9.1). For details on periodic measurement patterns, see [Periodic Measurement](#10.1).

## Overview

M5UnitUnified provides two code generation macros:

| Macro | Purpose | Target Base Class |
|-------|---------|-------------------|
| `M5_UNIT_COMPONENT_HPP_BUILDER` | Generates Component-derived class boilerplate | `Component` |
| `M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER` | Generates periodic measurement interface implementations | `PeriodicMeasurementAdapter<Derived, MD>` |

Both macros are defined in [src/M5UnitComponent.hpp:694-755]() and are designed to be placed in the class definition body of derived unit classes.

**Sources:** [src/M5UnitComponent.hpp:694-755]()

## Macro Location in Class Hierarchy

```mermaid
graph TB
    Component["Component<br/>━━━━━━━━━━<br/>Base class<br/>Virtual methods"]
    PMA["PeriodicMeasurementAdapter&lt;Derived, MD&gt;<br/>━━━━━━━━━━<br/>CRTP interface<br/>Pure virtual methods"]
    
    UnitClass["UnitCO2 (example)<br/>━━━━━━━━━━<br/>M5_UNIT_COMPONENT_HPP_BUILDER<br/>M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER"]
    
    BUILDER1["M5_UNIT_COMPONENT_HPP_BUILDER<br/>━━━━━━━━━━<br/>Generates:<br/>- Static members<br/>- Copy/move semantics<br/>- Virtual overrides"]
    
    BUILDER2["M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER<br/>━━━━━━━━━━<br/>Generates:<br/>- CRTP methods<br/>- Pure virtual overrides<br/>- CircularBuffer delegation"]
    
    Component -.inherits.-> UnitClass
    PMA -.inherits.-> UnitClass
    
    BUILDER1 -.expands in.-> UnitClass
    BUILDER2 -.expands in.-> UnitClass
    
    style Component fill:#f9f9f9
    style PMA fill:#f9f9f9
    style UnitClass fill:#e8f5e8
    style BUILDER1 fill:#fff5e1
    style BUILDER2 fill:#fff5e1
```

**Sources:** [src/M5UnitComponent.hpp:37-688]()

## M5_UNIT_COMPONENT_HPP_BUILDER Macro

### Purpose

`M5_UNIT_COMPONENT_HPP_BUILDER(cls, reg)` generates the standard boilerplate required for all `Component`-derived classes. This includes static member declarations, copy/move semantics control, and implementations of the three pure virtual identification methods that the `Component` base class requires.

**Sources:** [src/M5UnitComponent.hpp:694-721]()

### Macro Signature

```cpp
M5_UNIT_COMPONENT_HPP_BUILDER(cls, reg)
```

**Parameters:**
- `cls` - The derived class name (e.g., `UnitCO2`)
- `reg` - Default I2C address for the unit (e.g., `0x61`)

### Generated Code Structure

```mermaid
graph LR
    MACRO["M5_UNIT_COMPONENT_HPP_BUILDER<br/>(cls, reg)"]
    
    PUBLIC["public:<br/>━━━━━━━━━━<br/>DEFAULT_ADDRESS<br/>uid, attr, name<br/>Deleted copy ops<br/>Defaulted move ops"]
    
    PROTECTED["protected:<br/>━━━━━━━━━━<br/>unit_device_name()<br/>unit_identifier()<br/>unit_attribute()"]
    
    MACRO --> PUBLIC
    MACRO --> PROTECTED
    
    style MACRO fill:#fff5e1
    style PUBLIC fill:#e1ffe1
    style PROTECTED fill:#ffe1e1
```

**Sources:** [src/M5UnitComponent.hpp:694-721]()

### Generated Members Table

| Section | Generated Code | Purpose |
|---------|----------------|---------|
| **Public Static** | `constexpr static uint8_t DEFAULT_ADDRESS{(reg)}` | Default I2C address constant |
| | `static const types::uid_t uid` | Unique identifier (must be defined in .cpp) |
| | `static const types::attr_t attr` | Attribute bits (must be defined in .cpp) |
| | `static const char name[]` | Device name string (must be defined in .cpp) |
| **Copy Control** | `cls(const cls&) = delete` | Prohibits copy construction |
| | `cls& operator=(const cls&) = delete` | Prohibits copy assignment |
| | `cls(cls&&) noexcept = default` | Allows move construction |
| | `cls& operator=(cls&&) noexcept = default` | Allows move assignment |
| **Protected Overrides** | `virtual const char* unit_device_name() const override` | Returns `name` |
| | `virtual types::uid_t unit_identifier() const override` | Returns `uid` |
| | `virtual types::attr_t unit_attribute() const override` | Returns `attr` |

**Sources:** [src/M5UnitComponent.hpp:694-721]()

### Required Companion Definitions

The macro declares three static members that **must** be defined in the corresponding `.cpp` file:

```cpp
// In the .cpp file:
const types::uid_t UnitCO2::uid{0x12345678};
const types::attr_t UnitCO2::attr{attribute::AccessI2C};
const char UnitCO2::name[]{"UnitCO2"};
```

These definitions provide the actual values returned by the virtual methods.

**Sources:** [src/M5UnitComponent.hpp:20-22](), [src/M5UnitComponent.cpp:20-22]()

## M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER Macro

### Purpose

`M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER(cls, md)` generates the implementation code required for classes using the CRTP-based `PeriodicMeasurementAdapter<Derived, MD>` interface. This macro bridges the generic adapter interface with the unit's specific `CircularBuffer<MD>` data storage.

**Sources:** [src/M5UnitComponent.hpp:724-755](), [src/M5UnitComponent.hpp:607-687]()

### Macro Signature

```cpp
M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER(cls, md)
```

**Parameters:**
- `cls` - The derived class name (e.g., `UnitSCD40`)
- `md` - The measurement data structure type (e.g., `UnitSCD40::Data`)

### CRTP Integration Pattern

```mermaid
graph TB
    PMA["PeriodicMeasurementAdapter&lt;UnitSCD40, Data&gt;<br/>━━━━━━━━━━<br/>CRTP Base<br/>Calls static_cast&lt;Derived*&gt;(this)"]
    
    UnitSCD40["UnitSCD40<br/>━━━━━━━━━━<br/>public Component<br/>public PeriodicMeasurementAdapter&lt;UnitSCD40, Data&gt;"]
    
    BUILDER["M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER<br/>(UnitSCD40, Data)<br/>━━━━━━━━━━<br/>friend class PeriodicMeasurementAdapter&lt;UnitSCD40, Data&gt;<br/>oldest_periodic_data() - Called by oldest()<br/>latest_periodic_data() - Called by latest()<br/>Pure virtual overrides"]
    
    DATA["std::unique_ptr&lt;CircularBuffer&lt;Data&gt;&gt; _data<br/>━━━━━━━━━━<br/>Must be declared in UnitSCD40<br/>Stores measurement history"]
    
    PMA -.CRTP inherits.-> UnitSCD40
    BUILDER -.expands in.-> UnitSCD40
    DATA -.used by.-> BUILDER
    
    PMA -.calls.-> BUILDER
    
    style PMA fill:#f9f9f9
    style UnitSCD40 fill:#e8f5e8
    style BUILDER fill:#fff5e1
    style DATA fill:#e1f5ff
```

**Sources:** [src/M5UnitComponent.hpp:607-687](), [src/M5UnitComponent.hpp:724-755]()

### Generated Methods Table

| Method | Access | Return Type | Implementation | Purpose |
|--------|--------|-------------|----------------|---------|
| `oldest_periodic_data()` | `protected` | `md` | `!_data->empty() ? _data->front().value() : md{}` | CRTP requirement: returns oldest data |
| `latest_periodic_data()` | `protected` | `md` | `!_data->empty() ? _data->back().value() : md{}` | CRTP requirement: returns latest data |
| `available_periodic_measurement_data()` | `protected virtual` | `size_t` | `_data->size()` | Override: count of stored measurements |
| `empty_periodic_measurement_data()` | `protected virtual` | `bool` | `_data->empty()` | Override: is buffer empty |
| `full_periodic_measurement_data()` | `protected virtual` | `bool` | `_data->full()` | Override: is buffer full |
| `discard_periodic_measurement_data()` | `protected virtual` | `void` | `_data->pop_front()` | Override: remove oldest |
| `flush_periodic_measurement_data()` | `protected virtual` | `void` | `_data->clear()` | Override: clear all |

**Sources:** [src/M5UnitComponent.hpp:724-755]()

### Required Member Declaration

The macro assumes the derived class declares a `_data` member:

```cpp
class UnitSCD40 : public Component, 
                  public PeriodicMeasurementAdapter<UnitSCD40, Data> {
    // ... macro invocation here ...
private:
    std::unique_ptr<m5::container::CircularBuffer<Data>> _data{};
};
```

The macro generates all methods that delegate to this `_data` buffer.

**Sources:** [src/M5UnitComponent.hpp:602]()

## Complete Usage Pattern

### Typical Unit Class Structure

```mermaid
graph TD
    CLASS_DECL["Class Declaration<br/>━━━━━━━━━━<br/>class UnitExample"]
    
    INHERITANCE["Inheritance<br/>━━━━━━━━━━<br/>: public Component<br/>: public PeriodicMeasurementAdapter&lt;UnitExample, Data&gt;"]
    
    BUILDER1_INVOKE["M5_UNIT_COMPONENT_HPP_BUILDER<br/>(UnitExample, 0x62)"]
    
    BUILDER2_INVOKE["M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER<br/>(UnitExample, Data)"]
    
    CUSTOM_PUBLIC["public:<br/>━━━━━━━━━━<br/>Constructor<br/>begin()<br/>update()<br/>startPeriodicMeasurement()"]
    
    CUSTOM_PRIVATE["private:<br/>━━━━━━━━━━<br/>std::unique_ptr&lt;CircularBuffer&lt;Data&gt;&gt; _data{}"]
    
    CPP_DEFS["In .cpp file:<br/>━━━━━━━━━━<br/>const types::uid_t uid<br/>const types::attr_t attr<br/>const char name[]"]
    
    CLASS_DECL --> INHERITANCE
    INHERITANCE --> BUILDER1_INVOKE
    BUILDER1_INVOKE --> BUILDER2_INVOKE
    BUILDER2_INVOKE --> CUSTOM_PUBLIC
    CUSTOM_PUBLIC --> CUSTOM_PRIVATE
    CUSTOM_PRIVATE --> CPP_DEFS
    
    style CLASS_DECL fill:#e8f5e8
    style INHERITANCE fill:#f9f9f9
    style BUILDER1_INVOKE fill:#fff5e1
    style BUILDER2_INVOKE fill:#fff5e1
    style CUSTOM_PUBLIC fill:#e1f5ff
    style CUSTOM_PRIVATE fill:#e1f5ff
    style CPP_DEFS fill:#ffe1e1
```

**Sources:** [src/M5UnitComponent.hpp:37-688]()

### Method Call Flow Through Macros

```mermaid
sequenceDiagram
    participant User as "User Code"
    participant PMA as "PeriodicMeasurementAdapter"
    participant Macro as "Macro-Generated Methods"
    participant Buffer as "CircularBuffer<MD>"
    
    User->>PMA: oldest()
    Note over PMA: CRTP: static_cast<Derived*>(this)
    PMA->>Macro: oldest_periodic_data()
    Macro->>Buffer: empty() ?
    Buffer-->>Macro: false
    Macro->>Buffer: front().value()
    Buffer-->>Macro: Data
    Macro-->>PMA: Data
    PMA-->>User: Data
    
    User->>PMA: available()
    PMA->>Macro: available_periodic_measurement_data()
    Macro->>Buffer: size()
    Buffer-->>Macro: 5
    Macro-->>PMA: 5
    PMA-->>User: 5
    
    User->>PMA: flush()
    PMA->>Macro: flush_periodic_measurement_data()
    Macro->>Buffer: clear()
    Buffer-->>Macro: void
```

**Sources:** [src/M5UnitComponent.hpp:607-687](), [src/M5UnitComponent.hpp:724-755]()

## Interaction with Component Base Class

### Virtual Method Override Chain

```mermaid
graph TB
    Base["Component base class<br/>━━━━━━━━━━<br/>Pure virtual methods:<br/>unit_device_name()<br/>unit_identifier()<br/>unit_attribute()"]
    
    Macro["M5_UNIT_COMPONENT_HPP_BUILDER<br/>━━━━━━━━━━<br/>Implements overrides<br/>Returns static members"]
    
    Static["Static member definitions<br/>━━━━━━━━━━<br/>In .cpp file:<br/>const types::uid_t uid{}<br/>const types::attr_t attr{}<br/>const char name[]"]
    
    Public["Public API methods<br/>━━━━━━━━━━<br/>deviceName() → unit_device_name()<br/>identifier() → unit_identifier()<br/>attribute() → unit_attribute()"]
    
    Base -.requires overrides.-> Macro
    Macro -.references.-> Static
    Public -.calls.-> Macro
    
    style Base fill:#f9f9f9
    style Macro fill:#fff5e1
    style Static fill:#ffe1e1
    style Public fill:#e1f5ff
```

The `Component` base class declares public inline methods that delegate to protected virtual methods:

- `deviceName()` → `unit_device_name()` [src/M5UnitComponent.hpp:119-122]()
- `identifier()` → `unit_identifier()` [src/M5UnitComponent.hpp:124-127]()
- `attribute()` → `unit_attribute()` [src/M5UnitComponent.hpp:129-132]()

The macro generates the protected virtual overrides, which return the static members defined in the .cpp file.

**Sources:** [src/M5UnitComponent.hpp:119-132](), [src/M5UnitComponent.hpp:514-524](), [src/M5UnitComponent.hpp:694-721]()

## Design Rationale

### Motivation for Code Generation

| Problem | Solution via Macros |
|---------|---------------------|
| **Repetitive Declarations** | Each of 40+ units needs identical static member declarations | `M5_UNIT_COMPONENT_HPP_BUILDER` generates all at once |
| **Virtual Override Boilerplate** | Three virtual methods with trivial implementations per unit | Macro generates identical override patterns |
| **CRTP Complexity** | PeriodicMeasurementAdapter requires 7 methods with similar structure | `M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER` generates all |
| **Type Safety** | Each unit has different measurement data types | Macros are parameterized by type (`md`) |
| **Consistency** | Copy/move semantics must be uniform across units | Macro enforces `delete` copy, `default` move |
| **Maintenance** | Changes to boilerplate pattern affect 40+ files | Single macro definition point |

**Sources:** [src/M5UnitComponent.hpp:694-755]()

### Alternative Approaches Not Used

```mermaid
graph TB
    PROBLEM["Problem: Reduce Boilerplate"]
    
    ALT1["Templates<br/>━━━━━━━━━━<br/>✗ Can't template virtual methods<br/>✗ Can't parameterize static members<br/>✗ CRTP already used"]
    
    ALT2["Code Generator Script<br/>━━━━━━━━━━<br/>✗ Build complexity<br/>✗ Separate tool maintenance<br/>✗ IDE integration issues"]
    
    ALT3["Multiple Inheritance Helpers<br/>━━━━━━━━━━<br/>✗ Diamond problem<br/>✗ Virtual inheritance overhead<br/>✗ Static member conflicts"]
    
    CHOSEN["Preprocessor Macros<br/>━━━━━━━━━━<br/>✓ C++ native feature<br/>✓ Zero runtime cost<br/>✓ IDE expansion support<br/>✓ No build tools required"]
    
    PROBLEM --> ALT1
    PROBLEM --> ALT2
    PROBLEM --> ALT3
    PROBLEM --> CHOSEN
    
    style PROBLEM fill:#f9f9f9
    style ALT1 fill:#ffe1e1
    style ALT2 fill:#ffe1e1
    style ALT3 fill:#ffe1e1
    style CHOSEN fill:#e1ffe1
```

**Sources:** [src/M5UnitComponent.hpp:694-755]()

### Macro Limitations and Constraints

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **No Type Checking** | Errors only at expansion site | Clear documentation required |
| **Debugger Unfriendly** | Stack traces show macro line | Modern debuggers expand macros |
| **Name Collision Risk** | `cls` and `reg` parameters could conflict | Use distinctive parameter names |
| **Fixed Generation Pattern** | Can't customize without editing macro | Acceptable for uniform requirements |
| **Opaque to Static Analysis** | Some tools don't expand macros | Header comment documents generated code |

**Sources:** [src/M5UnitComponent.hpp:693](), [src/M5UnitComponent.hpp:723]()

## Summary

The two builder macros provide essential code generation services:

1. **`M5_UNIT_COMPONENT_HPP_BUILDER`**: Generates 8 declarations and 3 virtual method overrides for basic Component identity
2. **`M5_UNIT_COMPONENT_PERIODIC_MEASUREMENT_ADAPTER_HPP_BUILDER`**: Generates 7 method implementations for CRTP-based periodic measurement

Together, these macros eliminate approximately 30-40 lines of boilerplate per unit class, ensuring consistency across the library while maintaining compile-time type safety and zero runtime overhead.

**Sources:** [src/M5UnitComponent.hpp:694-755]()
