M5UnitUnified Parent-Child Hierarchies

# Parent-Child Hierarchies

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



This document explains the parent-child relationship system in M5UnitUnified, which enables hub units (such as `UnitPaHub`) to manage multiple child units through channel multiplexing. This mechanism supports daisy-chaining topologies where units connect to other units rather than directly to the I2C bus.

For information about the base `Component` class that implements this hierarchy, see [Component System](#3.1). For practical examples of using hub units with multiple children, see [Multiple Units Demo](#5.4).

---

## Hub Units and Daisy-Chaining

The parent-child hierarchy exists to support **hub units** that multiplex communication channels to multiple child devices. The most common example is the `UnitPaHub` series, which provides 6-8 I2C channels to connect multiple units to a single I2C address.

### Key Use Cases

| Use Case | Description | Example |
|----------|-------------|---------|
| **I2C Address Conflicts** | Connect multiple units with the same I2C address | Multiple `UnitENV3` sensors via `UnitPaHub` |
| **I2C Bus Extension** | Overcome physical I2C bus limitations | Long-distance sensor networks |
| **Organized Topologies** | Group related units under a single hub | Sensor cluster with shared power/ground |

**Sources:** [src/M5UnitComponent.hpp:237-270](), high-level architecture diagrams

---

## Component Tree Structure

Parent-child relationships form a tree structure where each component can have:
- **One parent** (or none if root-level)
- **Multiple children** (stored as a singly-linked list of siblings)
- **Previous/next sibling pointers** (for traversing the sibling list)

### Data Structure Layout

```mermaid
graph TB
    subgraph "Component Internal Pointers"
        Parent["Component*<br/>_parent<br/>(pointer to parent)"]
        Child["Component*<br/>_child<br/>(pointer to first child)"]
        Prev["Component*<br/>_prev<br/>(previous sibling)"]
        Next["Component*<br/>_next<br/>(next sibling)"]
    end
    
    subgraph "Example: PaHub with 3 Children"
        PaHub["UnitPaHub<br/>_parent = nullptr<br/>_child = Child0<br/>_prev = nullptr<br/>_next = nullptr"]
        
        Child0["UnitENV3<br/>Channel 0<br/>_parent = PaHub<br/>_prev = nullptr<br/>_next = Child1"]
        
        Child1["UnitVmeter<br/>Channel 1<br/>_parent = PaHub<br/>_prev = Child0<br/>_next = Child2"]
        
        Child2["UnitTVOC<br/>Channel 2<br/>_parent = PaHub<br/>_prev = Child1<br/>_next = nullptr"]
        
        PaHub -->|"_child"| Child0
        Child0 -->|"_next"| Child1
        Child1 -->|"_next"| Child2
        Child1 -->|"_prev"| Child0
        Child2 -->|"_prev"| Child1
        Child0 -.->|"_parent"| PaHub
        Child1 -.->|"_parent"| PaHub
        Child2 -.->|"_parent"| PaHub
    end
```

**Sources:** [src/M5UnitComponent.hpp:581-585](), [src/M5UnitComponent.cpp:100-122]()

---

## Channel Assignment

Each child component is assigned to a specific **channel number** on the parent hub. Channels are typically in the range `0-7` for most hub units.

### Channel Properties

```cpp
// Component class members related to channels
int16_t _channel{-1};  // -1 = no channel, [0...] = valid channel
uint8_t max_children{0};  // From component_config_t
```

### Adding Children with Channels

The `Component::add()` method establishes parent-child relationships:

```mermaid
graph LR
    subgraph "Component::add signature"
        Method["bool Component::add<br/>Component& child<br/>int16_t channel"]
    end
    
    subgraph "Validation Steps"
        V1["Check:<br/>childrenSize < max_children"]
        V2["Check:<br/>0 <= channel <= 255"]
        V3["Check:<br/>!existsChild channel"]
        V4["Check:<br/>!parent.isRegistered"]
        V5["Check:<br/>!child.isRegistered"]
    end
    
    subgraph "Actions"
        A1["add_child &child"]
        A2["child._channel = channel"]
        A3["child._parent = this"]
    end
    
    Method --> V1
    V1 --> V2
    V2 --> V3
    V3 --> V4
    V4 --> V5
    V5 --> A1
    A1 --> A2
    A2 --> A3
```

**Example Usage:**

```cpp
// From examples/MultipleUnits
UnitPaHub2 hub;
UnitVmeter vmeter;
UnitTVOC tvoc;

// Add children to specific channels
hub.add(vmeter, 0);  // Channel 0
hub.add(tvoc, 1);    // Channel 1

// Must add children BEFORE registering with UnitUnified
Units.add(hub, Wire);
```

**Sources:** [src/M5UnitComponent.cpp:67-98](), [src/M5UnitComponent.hpp:267]()

---

## Adapter Sharing Mechanism

Child components **share their parent's adapter** via `std::shared_ptr<Adapter>`. This avoids creating duplicate adapter instances for each child and enables proper channel routing through the parent.

### Adapter Propagation Flow

```mermaid
sequenceDiagram
    participant User
    participant UnitUnified
    participant Parent as "Parent Component<br/>(e.g., PaHub)"
    participant Child as "Child Component<br/>(e.g., UnitENV3)"
    participant Adapter as "shared_ptr<AdapterI2C>"
    
    User->>UnitUnified: Units.add(hub, Wire)
    UnitUnified->>Parent: assign(Wire)
    Parent->>Adapter: Create new AdapterI2C(Wire, addr)
    Note over Parent,Adapter: Parent._adapter = shared_ptr (use_count=1)
    
    UnitUnified->>UnitUnified: add_children(parent)
    loop For each child
        UnitUnified->>Parent: ensure_adapter(channel)
        Parent-->>UnitUnified: Return _adapter (shared_ptr)
        UnitUnified->>Child: child._adapter = parent._adapter
        Note over Parent,Child: Both share same adapter<br/>(use_count=2+)
    end
```

### Key Methods

**`Component::ensure_adapter()`** [src/M5UnitComponent.hpp:526-529]()
```cpp
// Default implementation: return parent's adapter for sharing
inline virtual std::shared_ptr<Adapter> ensure_adapter(const uint8_t /*ch*/)
{
    return _adapter;  // By default, offer my adapter for sharing
}
```

**`UnitUnified::add_children()`** [src/M5UnitUnified.cpp:117-141]()
```cpp
bool UnitUnified::add_children(Component& u)
{
    auto it = u.childBegin();
    while (it != u.childEnd()) {
        auto ch = it->channel();
        it->_manager = this;
        it->_adapter = u.ensure_adapter(ch);  // Share parent's adapter
        // ... registration continues
    }
}
```

**Adapter Reference Counting:**

| State | Parent use_count | Child use_count | Total |
|-------|-----------------|-----------------|-------|
| Parent only | 1 | - | 1 |
| Parent + 1 child | 1 | 1 | 2 |
| Parent + 3 children | 1 | 3 | 4 |

**Sources:** [src/M5UnitUnified.cpp:130](), [src/M5UnitComponent.hpp:526-529](), [src/M5UnitComponent.cpp:573]()

---

## Channel Selection Propagation

Before any I2C transaction, the system must select the correct channel on hub units. This is accomplished through **recursive channel selection** that propagates from child up through ancestors.

### Selection Propagation Algorithm

```mermaid
graph TB
    subgraph "Component::selectChannel flow"
        Start["Child: selectChannel channel"]
        HasParent{"hasParent?"}
        ParentSelect["parent->selectChannel<br/>this->channel"]
        LocalSelect["this->select_channel channel"]
        End["Return success"]
        
        Start --> HasParent
        HasParent -->|"Yes"| ParentSelect
        HasParent -->|"No"| LocalSelect
        ParentSelect --> LocalSelect
        LocalSelect --> End
    end
    
    subgraph "Example: 2-Level Hierarchy"
        GrandParent["GrandParent Hub<br/>select_channel 5"]
        Parent["Parent Hub at ch=5<br/>select_channel 2"]
        Child["Child Unit at ch=2<br/>select_channel 0"]
        
        Child -.->|"1. selectChannel 5"| Parent
        Parent -.->|"2. selectChannel 5"| GrandParent
        GrandParent -.->|"3. select_channel 5"| GrandParent
        Parent -.->|"4. select_channel 2"| Parent
        Child -.->|"5. select_channel 0"| Child
    end
```

### Implementation Details

**`Component::selectChannel()`** [src/M5UnitComponent.cpp:180-187]()
```cpp
bool Component::selectChannel(const uint8_t ch)
{
    bool ret{true};
    if (hasParent()) {
        ret = _parent->selectChannel(channel());  // Recursive parent selection
    }
    return ret && (select_channel(ch) == m5::hal::error::error_t::OK);
}
```

**`Component::select_channel()`** (Virtual) [src/M5UnitComponent.hpp:532-535]()
```cpp
// Default: no-op (non-hub units)
inline virtual m5::hal::error::error_t select_channel(const uint8_t)
{
    return m5::hal::error::error_t::OK;
}

// Hub units override this to send I2C commands for channel switching
```

**Used Before Every Transaction:**

[src/M5UnitComponent.cpp:189-194]()
```cpp
m5::hal::error::error_t Component::readWithTransaction(uint8_t* data, const size_t len)
{
    selectChannel(channel());  // Ensure correct channel is active
    auto r = adapter()->readWithTransaction(data, len);
    return r;
}
```

**Sources:** [src/M5UnitComponent.cpp:180-187](), [src/M5UnitComponent.cpp:189-194](), [src/M5UnitComponent.hpp:532-535]()

---

## Registration and Lifecycle

Parent-child relationships must be established **before** registration with `UnitUnified`. The manager recursively registers all children when the parent is added.

### Registration Sequence

```mermaid
sequenceDiagram
    participant App as "Application"
    participant Units as "UnitUnified"
    participant Parent
    participant Child1
    participant Child2
    
    Note over App: Setup Phase
    App->>Parent: new UnitPaHub()
    App->>Child1: new UnitENV3()
    App->>Child2: new UnitVmeter()
    
    App->>Parent: hub.add(child1, channel=0)
    Note over Parent,Child1: child1._parent = hub<br/>child1._channel = 0
    
    App->>Parent: hub.add(child2, channel=1)
    Note over Parent,Child2: child2._parent = hub<br/>child2._channel = 1
    
    Note over App: Registration Phase
    App->>Units: Units.add(hub, Wire)
    Units->>Parent: assign(Wire)
    Note over Parent: parent._adapter created<br/>parent._order = 1
    
    Units->>Units: add_children(hub)
    loop For each child
        Units->>Child1: child._manager = this
        Units->>Parent: ensure_adapter(channel)
        Parent-->>Units: shared_ptr to _adapter
        Units->>Child1: child._adapter = shared
        Note over Child1: child._order = 2+
    end
    
    Note over App: Begin Phase
    App->>Units: Units.begin()
    Units->>Parent: hub.begin()
    Units->>Child1: child1.begin()
    Units->>Child2: child2.begin()
```

### Key Constraints

| Constraint | Reason | Checked In |
|-----------|--------|-----------|
| Cannot add children after parent is registered | Adapter already assigned | `Component::add()` [line 83-87]() |
| Cannot register child separately | Would create duplicate adapters | `Component::add()` [line 88-91]() |
| Maximum children limited by `max_children` | Hub hardware constraint | `Component::add()` [line 69-72]() |
| Channels must be unique per parent | Prevents routing conflicts | `Component::add()` [line 79-82]() |

**Sources:** [src/M5UnitUnified.cpp:117-141](), [src/M5UnitComponent.cpp:67-98]()

---

## Querying the Hierarchy

The `Component` class provides methods and iterators to navigate the parent-child tree.

### Query Methods

| Method | Return Type | Description | Source |
|--------|-------------|-------------|--------|
| `hasParent()` | `bool` | True if component has a parent | [src/M5UnitComponent.hpp:241-244]() |
| `hasSiblings()` | `bool` | True if component has siblings | [src/M5UnitComponent.hpp:246-249]() |
| `hasChildren()` | `bool` | True if component has children | [src/M5UnitComponent.hpp:251-254]() |
| `childrenSize()` | `size_t` | Number of direct children | [src/M5UnitComponent.cpp:28-37]() |
| `existsChild(ch)` | `bool` | True if child exists on channel | [src/M5UnitComponent.cpp:39-45]() |
| `parent()` | `Component*` | Pointer to parent or nullptr | [src/M5UnitComponent.hpp:260-263]() |
| `child(ch)` | `Component*` | Pointer to child on channel | [src/M5UnitComponent.cpp:124-134]() |
| `channel()` | `int16_t` | Channel number (-1 if none) | [src/M5UnitComponent.hpp:143-147]() |

### Child Iteration

The component provides forward iterators to traverse children:

```mermaid
graph LR
    subgraph "Iterator Support"
        ChildBegin["childBegin<br/>returns first child"]
        ChildEnd["childEnd<br/>returns sentinel"]
        Iterator["child_iterator<br/>operator++<br/>advances to _next"]
    end
    
    subgraph "Usage Example"
        Code["auto it = parent.childBegin<br/>while it != parent.childEnd<br/>  process *it<br/>  ++it"]
    end
    
    ChildBegin --> Iterator
    Iterator --> ChildEnd
    Code -.uses.-> ChildBegin
    Code -.uses.-> ChildEnd
```

**Iterator Implementation:** [src/M5UnitComponent.hpp:273-336]()

```cpp
// Example: Iterate all children
for (auto it = hub.childBegin(); it != hub.childEnd(); ++it) {
    M5_LIB_LOGV("Child: %s on channel %d", it->deviceName(), it->channel());
}
```

**Used by UnitUnified:** [src/M5UnitUnified.cpp:120-139]()
```cpp
bool UnitUnified::add_children(Component& u)
{
    auto it = u.childBegin();
    while (it != u.childEnd()) {
        // Process child
        ++it;
    }
}
```

**Sources:** [src/M5UnitComponent.hpp:273-336](), [src/M5UnitComponent.cpp:28-37]()

---

## Example Topology

The following diagram illustrates a complete parent-child topology with a two-level hierarchy:

```mermaid
graph TB
    subgraph "I2C Bus"
        Wire["TwoWire<br/>SDA/SCL pins"]
    end
    
    subgraph "Root Level Components"
        PaHub["UnitPaHub2<br/>I2C: 0x70<br/>_parent = nullptr<br/>_child = Child0<br/>max_children = 6"]
        
        StandAlone["UnitCO2<br/>I2C: 0x62<br/>_parent = nullptr<br/>_child = nullptr"]
    end
    
    subgraph "PaHub Children Level 1"
        ENV3["UnitENV3<br/>Channel 0<br/>I2C: 0x44<br/>_parent = PaHub<br/>_adapter = PaHub._adapter"]
        
        Vmeter["UnitVmeter<br/>Channel 1<br/>I2C: 0x49<br/>_parent = PaHub<br/>_adapter = PaHub._adapter"]
        
        SubHub["UnitPaHub<br/>Channel 2<br/>I2C: 0x77<br/>_parent = PaHub<br/>_child = SubChild0"]
    end
    
    subgraph "SubHub Children Level 2"
        TVOC["UnitTVOC<br/>Channel 0<br/>I2C: 0x53<br/>_parent = SubHub<br/>_adapter = SubHub._adapter"]
        
        HEART["UnitHEART<br/>Channel 1<br/>I2C: 0x30<br/>_parent = SubHub<br/>_adapter = SubHub._adapter"]
    end
    
    Wire -->|"AdapterI2C"| PaHub
    Wire -->|"AdapterI2C"| StandAlone
    
    PaHub -->|"channel 0"| ENV3
    PaHub -->|"channel 1"| Vmeter
    PaHub -->|"channel 2"| SubHub
    
    SubHub -->|"channel 0"| TVOC
    SubHub -->|"channel 1"| HEART
    
    ENV3 -.->|"shared_ptr use_count++"| PaHub
    Vmeter -.->|"shared_ptr use_count++"| PaHub
    SubHub -.->|"shared_ptr use_count++"| PaHub
    
    TVOC -.->|"shared_ptr use_count++"| SubHub
    HEART -.->|"shared_ptr use_count++"| SubHub
```

**Channel Selection Example:**
- Reading from `HEART` requires: 
  1. Select channel 2 on `PaHub` (to reach `SubHub`)
  2. Select channel 1 on `SubHub` (to reach `HEART`)
  3. Perform I2C transaction at address 0x30

**Sources:** Architecture diagrams, [src/M5UnitComponent.cpp:180-187]()

---

## Debug Information

The `Component::debugInfo()` method outputs parent-child relationships for diagnostics:

**Format:** [src/M5UnitComponent.cpp:385-404]()
```cpp
std::string Component::debugInfo() const
{
    return m5::utility::formatString(
        "[%s]:ID{0X%08x}:%s CH:%d parent:%u children:%zu/%u",
        deviceName(), identifier(), adapter_info,
        channel(), hasParent(), childrenSize(), max_children
    );
}
```

**UnitUnified Tree Display:** [src/M5UnitUnified.cpp:165-185]()
```cpp
std::string UnitUnified::debugInfo() const
{
    // Recursively builds indented tree showing:
    // - Parent units at indent 0
    // - Children at indent +4 per level
    // - Sibling relationships via _next pointer
}
```

**Example Output:**
```
M5UnitUnified: 6 units
[PaHub2]:ID{0x12345678}:0xABCDEF:2 ADDR:70 CH:-1 parent:0 children:3/6
    [ENV3]:ID{0x23456789}:0xABCDEF:2 ADDR:44 CH:0 parent:1 children:0/0
    [Vmeter]:ID{0x3456789A}:0xABCDEF:2 ADDR:49 CH:1 parent:1 children:0/0
    [TVOC]:ID{0x456789AB}:0xABCDEF:2 ADDR:53 CH:2 parent:1 children:0/0
```

**Sources:** [src/M5UnitComponent.cpp:385-404](), [src/M5UnitUnified.cpp:165-185]()
