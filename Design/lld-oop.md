# LLD: OOP, SOLID and design patterns

How the LLD round works, OOP, UML, SOLID, modeling techniques, design patterns and machine-coding layout.

## Contents

- [How the round is graded](#how-the-round-is-graded)
- [The 6-step approach](#the-6-step-approach)
- [OOP in depth](#oop-in-depth)
  - [Classes, objects, attributes, methods](#classes-objects-attributes-methods)
  - [Encapsulation](#encapsulation)
  - [Abstraction: abstract classes and protocols](#abstraction-abstract-classes-and-protocols)
  - [Inheritance](#inheritance)
  - [Polymorphism](#polymorphism)
  - [Composition, aggregation, delegation](#composition-aggregation-delegation)
  - [Dataclasses, value objects, entities, enums](#dataclasses-value-objects-entities-enums)
  - [Useful dunder methods](#useful-dunder-methods)
  - [Exceptions as part of the design](#exceptions-as-part-of-the-design)
  - [Overloading, overriding and binding](#overloading-overriding-and-binding)
  - [Shallow vs deep copy](#shallow-vs-deep-copy)
  - [OOP questions from Java and C++ interviews](#oop-questions-from-java-and-c-interviews)
- [Class relationships and UML](#class-relationships-and-uml)
  - [Relationships (strongest → weakest coupling)](#relationships-strongest--weakest-coupling)
  - [Class diagram example (parking lot)](#class-diagram-example-parking-lot)
  - [Sequence diagram example (booking)](#sequence-diagram-example-booking)
- [SOLID with code](#solid-with-code)
  - [S — Single Responsibility Principle](#s--single-responsibility-principle)
  - [O — Open/Closed Principle](#o--openclosed-principle)
  - [L — Liskov Substitution Principle](#l--liskov-substitution-principle)
  - [I — Interface Segregation Principle](#i--interface-segregation-principle)
  - [D — Dependency Inversion Principle](#d--dependency-inversion-principle)
- [Other design principles](#other-design-principles)
- [Modeling techniques that come up in every problem](#modeling-techniques-that-come-up-in-every-problem)
  - [State machines with a transition table](#state-machines-with-a-transition-table)
  - [Interval overlap (bookings, meetings, rentals)](#interval-overlap-bookings-meetings-rentals)
  - [Allocation with fast lookup](#allocation-with-fast-lookup)
  - [Validate → compute → commit](#validate--compute--commit)
  - [IDs, time, and money](#ids-time-and-money)
  - [Thread-safety in LLD answers](#thread-safety-in-lld-answers)
- [Design patterns](#design-patterns)
  - [Creational](#creational)
  - [Structural](#structural)
  - [Behavioral](#behavioral)
  - [Other patterns that appear in LLD answers](#other-patterns-that-appear-in-lld-answers)
  - [Pattern quick-pick table](#pattern-quick-pick-table)
- [Machine-coding: layout, errors, tests](#machine-coding-layout-errors-tests)
  - [Project layout (90-minute round)](#project-layout-90-minute-round)
  - [Repository example](#repository-example)
  - [Testing in the round](#testing-in-the-round)
- [Follow-up questions in every LLD round](#follow-up-questions-in-every-lld-round)

---

**Code conventions:** Python 3.11+, standard library only. Every code block runs as-is (copy into a `.py` file) and ends with assertions. Money is in integer minor units (paise/cents) — never floats. Clocks are injected so tests don't sleep (concurrency chapters use real threads, so a few tests use short sleeps).

## How the round is graded

Two formats:
- **LLD discussion (45–60 min):** requirements, class diagram, key methods, some code, extensibility questions. Commonly reported at large product companies (Amazon, Microsoft, Uber, and sometimes Google at senior levels).
- **Machine coding (90–120 min):** working, runnable code; then a review where they add a feature or ask "what if". Commonly reported at Indian product companies and fintechs (Flipkart, Swiggy, PhonePe, Razorpay) and at Atlassian and Uber India.

Interview formats change and differ by team, so treat these as tendencies, not rules — ask your recruiter which format to expect.

| Area | What good looks like |
|---|---|
| Requirements | You ask questions and write down what's in and out of scope |
| Modeling | Right entities; each class has one clear job; no god class |
| Correctness | Invariants hold; invalid input and invalid state transitions are rejected; failed operations change nothing |
| Extensibility | A new type (vehicle, payment, discount) = a new class, not edits to `if/elif` chains |
| Patterns | Used where they solve a real problem; you can name the problem |
| Code quality | Clear names, small methods, custom exceptions, type hints, no global mutable state |
| Concurrency awareness | You can say what breaks with two concurrent users and how to fix it |
| Working code | It runs; you demo it |

**Biggest SDE2 mistakes:** coding before clarifying; one giant `Manager` class; patterns forced where they don't help; inheritance for everything; code that doesn't run at the end; ignoring edge cases (full lot, duplicate request, invalid state).


## The 6-step approach

1. **Clarify (5 min):** actors, core use cases, rules, limits. Write "Out of scope: payments, auth, persistence, UI."
2. **Entities and ownership (5 min):** nouns → classes. Decide **who owns each piece of mutable state** (one owner per invariant).
3. **Public API (5 min):** methods on the main service — your contract. Inputs, outputs, errors.
4. **Variation points → patterns:** what changes independently? (pricing, assignment, discount, notification channel, state) → Strategy / State / Observer / Factory.
5. **Code:** models → service happy path → validation → edge cases. Keep it runnable at every step.
6. **Demo + discuss:** one success, one rejection, one edge case. Then: concurrency, persistence, scale, tests.

**Invariant-first habit:** before coding, write 1–3 rules that must always hold. Example (parking): "a spot holds at most one vehicle; a vehicle has at most one active ticket." Then every method:
- **validates everything first**, and only then mutates (so a failure leaves state unchanged);
- updates all related state **together** in the one owning class.


## OOP in depth

### Classes, objects, attributes, methods

- **Class:** a blueprint (data + behavior). **Object/instance:** one concrete thing made from it.
- **Instance attributes** (`self.x`) are per object. **Class attributes** are shared by all instances — never use a mutable class attribute as per-object state.
- **Instance methods** get `self`; **class methods** get `cls` (alternative constructors); **static methods** get neither (helpers that belong to the class's namespace).
- **Identity vs equality:** `a is b` (same object) vs `a == b` (equal values, `__eq__`).

```python
class Account:
    bank_name = "DemoBank"                 # class attribute: shared
    _next_id = 1

    def __init__(self, owner: str, balance: int = 0):
        self.id = Account._next_id         # instance attributes
        Account._next_id += 1
        self.owner = owner
        self._balance = balance

    @classmethod
    def with_bonus(cls, owner: str) -> "Account":   # alternative constructor
        return cls(owner, balance=500)

    @staticmethod
    def is_valid_amount(amount: int) -> bool:        # helper, no self/cls
        return isinstance(amount, int) and amount > 0

a, b = Account("asha"), Account.with_bonus("ravi")
assert (a.id, b.id) == (1, 2) and b._balance == 500
assert Account.is_valid_amount(10) and not Account.is_valid_amount(-1)
assert a.bank_name == b.bank_name == "DemoBank"
```

**Mutable class attribute bug (classic interview question):**
```python
class Bad:
    items = []                 # shared by ALL instances
    def add(self, x): self.items.append(x)

class Good:
    def __init__(self): self.items = []   # one list per instance
    def add(self, x): self.items.append(x)

b1, b2 = Bad(), Bad(); b1.add(1)
assert b2.items == [1]                   # surprise: leaked across objects
g1, g2 = Good(), Good(); g1.add(1)
assert g2.items == []
```
Same family: `def f(x, acc=[])` — default arguments are evaluated once, so the list is shared across calls. Use `acc=None` and inside: `if acc is None: acc = []`.

### Encapsulation

- The object **owns its state** and exposes operations that keep it valid. Outsiders can't put it into an invalid state.
- Python has no `private`; conventions: `_name` (internal), `__name` (name-mangled, rarely needed).
- **Properties** expose read access (or validated writes) without exposing the field.
- Don't return internal mutable collections — return copies or read-only views.

```python
class BankAccount:
    def __init__(self, balance: int = 0):
        if balance < 0:
            raise ValueError("negative opening balance")
        self._balance = balance
        self._history: list[tuple[str, int]] = []

    @property
    def balance(self) -> int:              # read-only from outside
        return self._balance

    @property
    def history(self) -> tuple:            # a copy, not the internal list
        return tuple(self._history)

    def withdraw(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self._balance:
            raise ValueError("insufficient funds")   # validate before mutating
        self._balance -= amount
        self._history.append(("withdraw", amount))

acct = BankAccount(100)
acct.withdraw(30)
assert acct.balance == 70 and acct.history == (("withdraw", 30),)
try:
    acct.balance = 10**9
    assert False
except AttributeError:
    pass                                    # no setter → can't bypass rules
```

### Abstraction: abstract classes and protocols

- Callers depend on **what** something does, not **how**.
- `abc.ABC` + `@abstractmethod`: a base class that can't be instantiated until subclasses implement the methods. Good when you also share code.
- `typing.Protocol`: structural typing ("anything with a `pay(amount)` method") — no inheritance needed. Good for loose coupling.
- In Python, a plain **callable** is often the simplest abstraction for a one-method strategy.

```python
from abc import ABC, abstractmethod
from typing import Protocol

class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, amount: int) -> str: ...

    def pay_with_receipt(self, amount: int) -> str:     # shared behavior in the base
        return f"receipt:{self.pay(amount)}"

class Upi(PaymentMethod):
    def pay(self, amount): return f"upi:{amount}"

try:
    PaymentMethod()
    assert False
except TypeError:
    pass                                            # abstract → can't instantiate

class Notifier(Protocol):
    def send(self, user: str, msg: str) -> None: ...

class SmsNotifier:                                   # no inheritance from Notifier
    def __init__(self): self.sent = []
    def send(self, user, msg): self.sent.append((user, msg))

def notify_all(n: Notifier, users):                 # depends on the shape only
    for u in users:
        n.send(u, "hi")

sms = SmsNotifier()
notify_all(sms, ["a", "b"])
assert Upi().pay_with_receipt(5) == "receipt:upi:5" and len(sms.sent) == 2
```

**Abstract class vs interface (Java/C++ angle):** an abstract class can hold state and shared code; a class can extend only one (Java). An interface defines a contract; a class can implement many. Python's ABC plays both roles; Protocol is the closest to a pure interface.

### Inheritance

- "**is-a**" with **substitutability**: a subclass must work anywhere the parent works (Liskov).
- `super()` calls the parent's implementation (follows the **MRO** — method resolution order).
- Multiple inheritance exists in Python (mixins), but keep it to small, independent mixins.
- **When not to inherit:** to reuse a few fields or helpers, to model roles that change at runtime (a user who becomes an admin), or variants that combine (weekend + truck pricing → subclass explosion). Use composition instead.

```python
class Vehicle:
    wheels = 4
    def __init__(self, plate: str):
        self.plate = plate
    def describe(self) -> str:
        return f"{type(self).__name__}({self.plate}, {self.wheels} wheels)"

class Bike(Vehicle):
    wheels = 2

class Truck(Vehicle):
    wheels = 6
    def __init__(self, plate: str, load_tons: int):
        super().__init__(plate)            # reuse parent initialization
        self.load_tons = load_tons
    def describe(self):
        return super().describe() + f" load={self.load_tons}t"

assert Bike("B1").describe() == "Bike(B1, 2 wheels)"
assert Truck("T1", 10).describe() == "Truck(T1, 6 wheels) load=10t"
assert [c.__name__ for c in Truck.__mro__] == ["Truck", "Vehicle", "object"]
```

### Polymorphism

- **Subtype polymorphism:** one call site, many implementations (`shape.area()`).
- **Duck typing:** Python cares that the method exists, not the type.
- **Operator overloading** via dunder methods (`__add__`, `__lt__`, `__eq__`).
- Replaces `if type == ...` chains → new behavior = new class.

```python
import math

class Shape:
    def area(self) -> float:
        raise NotImplementedError

class Circle(Shape):
    def __init__(self, r): self.r = r
    def area(self): return math.pi * self.r ** 2

class Rect(Shape):
    def __init__(self, w, h): self.w, self.h = w, h
    def area(self): return self.w * self.h

shapes = [Circle(1), Rect(2, 3)]
assert round(sum(s.area() for s in shapes), 2) == 9.14      # no if/else on type
```

### Composition, aggregation, delegation

- **Composition (has-a, owns):** the part lives and dies with the whole (an `Order` owns its `OrderLine`s).
- **Aggregation (has-a, shares):** the part exists independently (a `Team` has `Player`s who exist without it).
- **Delegation:** an object forwards work to a component (`Car.start()` → `self.engine.start()`).
- **Composition over inheritance:** assemble behavior from small parts you can swap at runtime.

```python
class PetrolEngine:
    def start(self): return "vroom"

class ElectricEngine:
    def start(self): return "hum"

class Car:
    def __init__(self, engine):            # composed, swappable
        self.engine = engine
    def start(self):
        return self.engine.start()         # delegation

car = Car(PetrolEngine())
assert car.start() == "vroom"
car.engine = ElectricEngine()              # change behavior without a subclass
assert car.start() == "hum"
```

### Dataclasses, value objects, entities, enums

- **Entity:** has an identity that persists while attributes change (User #42 changes email, still the same user). Equality by ID.
- **Value object:** defined only by its values, immutable (Money(500, "INR"), Location(lat, lng), DateRange). Equality by value. Use `@dataclass(frozen=True)`.
- **Enums** for fixed sets (statuses, types) — no magic strings.
- `field(default_factory=list)` for mutable defaults. `order=True` gives comparisons. `slots=True` saves memory.

```python
from dataclasses import dataclass, field
from enum import Enum

@dataclass(frozen=True)
class Money:
    amount: int                  # minor units
    currency: str = "INR"

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("currency mismatch")
        return Money(self.amount + other.amount, self.currency)

class OrderStatus(Enum):
    PLACED = "placed"
    SHIPPED = "shipped"

@dataclass
class Order:                     # entity: mutable, identified by id
    id: int
    status: OrderStatus = OrderStatus.PLACED
    lines: list[Money] = field(default_factory=list)

    def __eq__(self, other):
        return isinstance(other, Order) and other.id == self.id
    def __hash__(self): return hash(self.id)

assert Money(100) + Money(50) == Money(150)          # value equality
assert len({Money(1), Money(1)}) == 1                # frozen → hashable
o1, o2 = Order(1), Order(1, OrderStatus.SHIPPED)
assert o1 == o2                                      # same identity
assert hash(o1) == hash(o2) and len({o1, o2}) == 1   # equal → same hash
try:
    Money(1).amount = 5
    assert False
except Exception:
    pass                                             # immutable
```

### Useful dunder methods

| Method | Purpose |
|---|---|
| `__repr__` / `__str__` | Debug / user-facing text |
| `__eq__` + `__hash__` | Equality and use as dict keys / in sets (must agree: equal objects → equal hashes) |
| `__lt__` (+ `functools.total_ordering`) | Sorting, heaps |
| `__len__`, `__iter__`, `__contains__`, `__getitem__` | Make a collection behave like one |
| `__enter__` / `__exit__` | Context managers (`with`) for resources/locks |
| `__call__` | Object usable as a function (strategy objects) |

```python
import heapq
from functools import total_ordering

@total_ordering
class Task:
    def __init__(self, priority: int, name: str):
        self.priority, self.name = priority, name
    def __eq__(self, other): return self.priority == other.priority
    def __lt__(self, other): return self.priority < other.priority
    def __repr__(self): return f"Task({self.priority}, {self.name!r})"

class Playlist:
    def __init__(self, songs): self._songs = list(songs)
    def __len__(self): return len(self._songs)
    def __iter__(self): return iter(self._songs)
    def __contains__(self, s): return s in self._songs

heap = [Task(3, "c"), Task(1, "a"), Task(2, "b")]
heapq.heapify(heap)
assert heapq.heappop(heap).name == "a" and Task(1, "x") <= Task(2, "y")
p = Playlist(["x", "y"])
assert len(p) == 2 and "y" in p and list(p) == ["x", "y"]
```

### Exceptions as part of the design

- Define a small hierarchy: `class DomainError(Exception)`, then `NotFound`, `InvalidState`, `InsufficientFunds`…
- Raise specific errors; don't return `None`/`False` for failures (callers forget to check).
- Validate at the service boundary; inside, trust your invariants.
- Never swallow exceptions silently; convert to domain errors at boundaries (e.g., a provider's HTTP error → `PaymentFailed`).

```python
class DomainError(Exception): ...
class NotFound(DomainError): ...
class InvalidState(DomainError): ...

def find(store: dict, key):
    try:
        return store[key]
    except KeyError:
        raise NotFound(f"{key} not found") from None

try:
    find({}, "x")
except DomainError as e:            # callers can catch the whole family
    assert isinstance(e, NotFound)
```

### Overloading, overriding and binding

- **Overriding:** a subclass provides its own version of a method the parent defines (same name, same signature). Which version runs is decided **at runtime** from the object's actual type — *dynamic binding* (runtime polymorphism).
- **Overloading:** several methods with the same name but **different parameter lists** in one class (`add(int, int)`, `add(double, double)`). Java/C++ pick one **at compile time** from the argument types — *static binding*.
- Python has no overloading by signature: a second `def add` simply replaces the first. Use default arguments, `*args`, or `functools.singledispatch` (dispatch on the first argument's type).

```python
from functools import singledispatch

class Animal:
    def speak(self): return "..."

class Dog(Animal):
    def speak(self): return "woof"          # override → chosen at runtime

# static type says Animal; dynamic type decides
def talk(a: Animal): return a.speak()
assert talk(Dog()) == "woof"

@singledispatch
def area(shape): raise TypeError("unknown shape")

@area.register
def _(r: tuple): return r[0] * r[1]           # rectangle as (w, h)

@area.register
def _(radius: float): return round(3.14159 * radius * radius, 2)

assert area((2, 3)) == 6 and area(1.0) == 3.14
```

### Shallow vs deep copy

A classic bug source: copying an object that holds other mutable objects.

```python
import copy

order = {"id": 1, "items": [{"sku": "tee", "qty": 1}]}

shallow = copy.copy(order)           # new outer dict, SAME inner list
shallow["items"][0]["qty"] = 5
assert order["items"][0]["qty"] == 5  # original changed too!

order = {"id": 1, "items": [{"sku": "tee", "qty": 1}]}
deep = copy.deepcopy(order)          # copies everything recursively
deep["items"][0]["qty"] = 5
assert order["items"][0]["qty"] == 1
```
In Java the same question appears as "how does `clone()` behave?"; in C++ as "what does the default copy constructor do with a pointer member?" — the answer is the same idea: it copies the reference/pointer, not what it points to.

### OOP questions from Java and C++ interviews

Even if you code in Python, interviewers often ask these. Short, correct answers are enough.

**Abstract class vs interface (Java)**
- Abstract class: can have state (fields), constructors, implemented and abstract methods; a class extends only **one**.
- Interface: a contract; a class implements **many**. Since Java 8 interfaces can have `default` and `static` methods, so the difference is mostly "state + single inheritance" vs "contract + multiple".
- Rule of thumb: interface for a capability (`Comparable`, `Runnable`), abstract class for a shared base with real code.

**Access modifiers**

| | Java | C++ | Python |
|---|---|---|---|
| Everyone | `public` | `public` | default |
| Subclasses (+ same package in Java) | `protected` | `protected` | `_name` convention |
| Only this class | `private` | `private` | `__name` (name mangling) |
| Same package only | (no modifier) | — | — |

**`final` / `sealed`:** `final` class can't be subclassed, `final` method can't be overridden, `final` variable can't be reassigned. Java 17 `sealed` classes allow only listed subclasses (useful for closed hierarchies like `Shape permits Circle, Square`).

**C++ virtual functions and the vtable**
- A method is overridable at runtime only if declared `virtual`. Each class with virtual methods has a **vtable** (table of function pointers); each object carries a hidden pointer to its class's vtable. A virtual call = follow the pointer, look up the slot, jump. That's the mechanism behind runtime polymorphism.
- **Virtual destructor:** if you delete a derived object through a base pointer and the base destructor isn't `virtual`, the derived destructor never runs → leak. Rule: any class meant for inheritance has a virtual destructor.

**The diamond problem (multiple inheritance)**

```text
        Device
       /      \
   Printer   Scanner
       \      /
     MultiFunction      → which Device.power_on() does MultiFunction inherit? Is Device's state stored twice?
```
- C++: without `virtual` inheritance, `Device` is stored twice; `virtual` inheritance shares one copy.
- Java: avoids it by allowing multiple inheritance of interfaces only (and forces you to override clashing default methods).
- Python: uses the **MRO** (C3 linearization) — a single, predictable order: `MultiFunction → Printer → Scanner → Device`.

```python
class Device:
    def power_on(self): return "device"
class Printer(Device):
    def power_on(self): return "printer>" + super().power_on()
class Scanner(Device):
    def power_on(self): return "scanner>" + super().power_on()
class MultiFunction(Printer, Scanner):
    pass

assert [c.__name__ for c in MultiFunction.__mro__] == ["MultiFunction", "Printer", "Scanner", "Device", "object"]
# super() follows the MRO, Device runs once
assert MultiFunction().power_on() == "printer>scanner>device"
```

**Constructors, destructors and RAII**
- C++ **RAII** (resource acquisition is initialization): acquire a resource in the constructor, release it in the destructor; when the object goes out of scope, cleanup is guaranteed. `std::lock_guard`, `std::unique_ptr` work this way.
- Python's equivalent is the **context manager** (`with open(...)`, `with lock:`) — don't rely on `__del__`, its timing isn't guaranteed.
- Java uses try-with-resources (`AutoCloseable`).

**Composition vs inheritance, once more:** if an interviewer asks "why not just subclass?", the strongest answers are: subclass explosion when variations combine, fragile base classes (a parent change breaks children), and LSP violations. See [Class relationships and UML](#class-relationships-and-uml) and [SOLID with code](#solid-with-code).


## Class relationships and UML

### Relationships (strongest → weakest coupling)

| Relationship | Meaning | Example | UML arrow |
|---|---|---|---|
| **Inheritance (generalization)** | is-a | `Car` is a `Vehicle` | solid line, hollow triangle `<\|--` |
| **Realization** | implements an interface | `Upi` implements `PaymentMethod` | dashed line, hollow triangle `<\|..` |
| **Composition** | owns; part dies with the whole | `Order` ◆— `OrderLine` | filled diamond `*--` |
| **Aggregation** | has; part lives independently | `Team` ◇— `Player` | hollow diamond `o--` |
| **Association** | knows about / uses long-term | `Driver` — `Car` | plain line `--` |
| **Dependency** | uses temporarily (parameter, local) | `ReportService` uses `Formatter` | dashed arrow `..>` |

**Multiplicity:** `1`, `0..1`, `*`, `1..*` on each end (one `Order` has `1..*` lines).

### Class diagram example (parking lot)

On a whiteboard, boxes with the important fields and methods, and labelled lines between them, are all anyone expects:

```text
┌──────────────────────────┐ 1      * ┌──────────────────┐
│ ParkingLot               │◆─────────│ Spot             │
│ - spots: list[Spot]      │  owns    │ + id: str        │
│ - tickets: dict          │          │ + size: SpotSize │
│ + park(vehicle) → Ticket │          │ + floor: int     │
│ + exit(ticket_id) → int  │          └──────────────────┘
└──────────────────────────┘
      │ 1                │ uses
      │ ◇ active         ▼
      │ *       ┌─────────────────────────┐
┌─────▼──────┐  │ «interface»             │
│ Ticket     │  │ PricingStrategy         │
│ + id: int  │  │ + price(vehicle, secs)  │
│ + plate    │  └─────────────────────────┘
│ + spot_id  │              △ implements
│ + entered  │              ┊
└────────────┘     ┌────────┴───────┐
                   │ HourlyPricing  │
                   └────────────────┘
```

- `◆──` composition: spots don't exist without the lot.
- `◇──` aggregation: active tickets are tracked by the lot but are their own objects.
- `──▶ uses`: dependency on an interface, so pricing can be swapped.
- `△ ┊` realization: `HourlyPricing` implements `PricingStrategy`.

### Sequence diagram example (booking)

Time runs downwards; each arrow is a call (solid) or a return (dashed):

```text
User        BookingService      SeatRepository     PaymentGateway
 │ hold(show, seats) │                  │                  │
 │──────────────────►│ hold_all_or_none(seats)             │
 │                   │─────────────────►│                  │
 │                   │◄ ─ ─ hold_id ─ ─ │                  │
 │◄ ─ ─ hold_id ─ ─ ─│                  │                  │
 │ confirm(hold_id)  │                  │                  │
 │──────────────────►│ charge(amount, key=hold_id)         │
 │                   │────────────────────────────────────►│
 │                   │◄ ─ ─ ─ ─ ─ ─ ─ ─ success ─ ─ ─ ─ ─ ─│
 │                   │ mark_booked(hold_id)                │
 │                   │─────────────────►│                  │
 │◄ ─ ─ booking ─ ─ ─│                  │                  │
```

In interviews, a quick text version is fine: `ParkingLot 1──* Spot`, `ParkingLot ──> PricingStrategy`.


## SOLID with code

### S — Single Responsibility Principle

**A class should have one reason to change.** "Reason to change" = one stakeholder/concern (business rules, formatting, persistence, notification).

```python
# BAD: business rules, formatting and persistence in one class.
class InvoiceBad:
    def __init__(self, items): self.items = items
    def total(self): return sum(p * q for p, q in self.items)
    def to_html(self): return f"<b>{self.total()}</b>"        # presentation
    def save(self, db): db.append(self.total())                 # persistence

# GOOD: each class changes for one reason.
class Invoice:
    def __init__(self, items): self.items = items
    def total(self) -> int: return sum(p * q for p, q in self.items)

class InvoiceHtmlRenderer:
    def render(self, invoice: Invoice) -> str: return f"<b>{invoice.total()}</b>"

class InvoiceRepository:
    def __init__(self): self.rows = []
    def save(self, invoice: Invoice) -> None: self.rows.append(invoice.total())

inv = Invoice([(100, 2), (50, 1)])
repo = InvoiceRepository(); repo.save(inv)
assert InvoiceHtmlRenderer().render(inv) == "<b>250</b>" and repo.rows == [250]
```

### O — Open/Closed Principle

**Open for extension, closed for modification:** add behavior by adding code, not by editing tested code.

```python
from abc import ABC, abstractmethod

# BAD: every new customer type edits this function.
def discount_bad(kind: str, amount: int) -> int:
    if kind == "regular": return 0
    elif kind == "premium": return amount // 10
    elif kind == "vip": return amount // 5
    raise ValueError(kind)

# GOOD: new types are new classes; the checkout code never changes.
class DiscountPolicy(ABC):
    @abstractmethod
    def discount(self, amount: int) -> int: ...

class Regular(DiscountPolicy):
    def discount(self, amount): return 0

class Premium(DiscountPolicy):
    def discount(self, amount): return amount // 10

class Vip(DiscountPolicy):              # added later without touching checkout()
    def discount(self, amount): return amount // 5

def checkout(amount: int, policy: DiscountPolicy) -> int:
    return amount - policy.discount(amount)

assert checkout(1000, Premium()) == 900 and checkout(1000, Vip()) == 800
```

### L — Liskov Substitution Principle

**Subtypes must be usable wherever the base type is expected without breaking correctness.** Subclasses must not strengthen preconditions, weaken postconditions, or throw unexpected errors.

```python
# BAD: Square breaks Rectangle's contract (setting width changes height).
class Rectangle:
    def __init__(self, w, h): self.w, self.h = w, h
    def set_width(self, w): self.w = w
    def area(self): return self.w * self.h

class SquareBad(Rectangle):
    def __init__(self, s): super().__init__(s, s)
    def set_width(self, w): self.w = self.h = w

def stretch(r: Rectangle):
    r.set_width(10)
    return r.area()            # caller expects 10 * original height

assert stretch(Rectangle(2, 3)) == 30
assert stretch(SquareBad(3)) == 100          # violates the expectation (30)

# GOOD: don't model Square as a mutable Rectangle; share a smaller abstraction.
class Shape:
    def area(self) -> int: raise NotImplementedError

class Rect(Shape):
    def __init__(self, w, h): self.w, self.h = w, h
    def area(self): return self.w * self.h

class Square(Shape):
    def __init__(self, s): self.s = s
    def area(self): return self.s * self.s

assert [s.area() for s in (Rect(2, 3), Square(3))] == [6, 9]
```

Other classic LSP smells: `Penguin(Bird)` with `fly()` raising; a `ReadOnlyList(list)` whose `append` raises. Fix by splitting the abstraction (`Bird` vs `FlyingBird`).

### I — Interface Segregation Principle

**Clients shouldn't depend on methods they don't use.** Prefer several small interfaces over one fat one.

```python
from abc import ABC, abstractmethod

# BAD: a basic printer is forced to implement scan/fax.
class MachineBad(ABC):
    @abstractmethod
    def print(self, doc): ...
    @abstractmethod
    def scan(self, doc): ...
    @abstractmethod
    def fax(self, doc): ...

# GOOD: small role interfaces, combine as needed.
class Printer(ABC):
    @abstractmethod
    def print(self, doc): ...

class Scanner(ABC):
    @abstractmethod
    def scan(self, doc): ...

class BasicPrinter(Printer):
    def print(self, doc): return f"printed {doc}"

class OfficeMachine(Printer, Scanner):
    def print(self, doc): return f"printed {doc}"
    def scan(self, doc): return f"scanned {doc}"

assert BasicPrinter().print("a") == "printed a"
assert OfficeMachine().scan("b") == "scanned b"
```

### D — Dependency Inversion Principle

**High-level modules depend on abstractions, not concrete low-level modules.** Inject dependencies (constructor injection) → swappable and testable.

```python
from typing import Protocol

class EmailSender(Protocol):
    def send(self, to: str, body: str) -> None: ...

# BAD: OrderService creates a concrete SMTP client inside → can't test without SMTP.
# class OrderService:
#     def __init__(self): self.mailer = SmtpMailer("smtp.prod")

# GOOD: depend on the abstraction, receive it from outside.
class OrderService:
    def __init__(self, mailer: EmailSender):
        self._mailer = mailer
    def place(self, user_email: str, order_id: int) -> None:
        self._mailer.send(user_email, f"order {order_id} placed")

class FakeMailer:
    def __init__(self): self.outbox = []
    def send(self, to, body): self.outbox.append((to, body))

fake = FakeMailer()
OrderService(fake).place("a@x.com", 7)
assert fake.outbox == [("a@x.com", "order 7 placed")]
```

**DIP vs DI vs IoC:** DIP is the principle (depend on abstractions). Dependency injection is a technique (pass dependencies in). Inversion of control is the broader idea (a framework/container wires things and calls your code).


## Other design principles

| Principle | Meaning | In practice |
|---|---|---|
| **DRY** | Each piece of knowledge has one source | One validation function, not five copies. But don't merge code that only *looks* similar (it may change for different reasons). |
| **KISS** | Simplest design that works | A dict + lock beats a custom concurrent structure in a 90-min round. |
| **YAGNI** | Don't build what isn't required yet | No plugin system "for later". Leave a seam (interface) instead. |
| **Composition over inheritance** | Combine small parts | Strategy objects instead of subclass trees. |
| **High cohesion, low coupling** | Related things together; few dependencies between modules | A `Cart` owns cart logic; it doesn't reach into payment internals. |
| **Law of Demeter** | Talk only to immediate friends | `order.total()`, not `order.cart.items[0].product.price.amount`. |
| **Tell, don't ask** | Tell an object to do something instead of pulling its data and deciding outside | `account.withdraw(50)` rather than `if account.balance >= 50: account.balance -= 50`. |
| **Fail fast** | Detect invalid input/state early with clear errors | Validate in constructors and at service entry. |
| **Separation of concerns** | Different concerns in different layers | Parsing input ≠ business logic ≠ storage. |
| **Program to an interface** | Depend on contracts | Accept `PaymentMethod`, not `RazorpayClient`. |


## Modeling techniques that come up in every problem

### State machines with a transition table

```python
from enum import Enum, auto

class Status(Enum):
    CREATED = auto(); PAID = auto(); SHIPPED = auto(); DELIVERED = auto(); CANCELLED = auto()

ALLOWED = {
    Status.CREATED: {Status.PAID, Status.CANCELLED},
    Status.PAID: {Status.SHIPPED, Status.CANCELLED},
    Status.SHIPPED: {Status.DELIVERED},
    Status.DELIVERED: set(),
    Status.CANCELLED: set(),
}

def transition(current: Status, new: Status) -> Status:
    if new not in ALLOWED[current]:
        raise ValueError(f"{current.name} -> {new.name} not allowed")
    return new

s = transition(Status.CREATED, Status.PAID)
try:
    transition(s, Status.DELIVERED); assert False
except ValueError:
    pass
```

### Interval overlap (bookings, meetings, rentals)

Two half-open intervals `[a1, a2)` and `[b1, b2)` overlap **iff `a1 < b2 and b1 < a2`**. Back-to-back (`a2 == b1`) doesn't overlap. Use half-open intervals everywhere to avoid off-by-one bugs.

### Allocation with fast lookup

- Smallest free spot of size ≥ k → a min-heap (or sorted list) per size.
- Nearest available driver → geo cell index; for interviews, a scan with `min(..., key=distance)` is fine; mention the index.
- Free items per type → `dict[type, set[id]]` for O(1) pick/release.

### Validate → compute → commit

```
def operation(...):
    1. validate all inputs and preconditions (raise on failure)
    2. compute the result (pure, may raise)
    3. commit all state changes together (no raising after this point)
```
This makes every failure leave state unchanged — the most common correctness bug in machine-coding rounds.

### IDs, time, and money

- IDs: `itertools.count(1)` per service, or `uuid4()`.
- Time: inject `clock=time.monotonic` (durations) or `datetime` provider (calendar dates); tests pass a fake.
- Money: integers in minor units; when splitting, distribute the remainder explicitly so parts sum to the total.

```python
def split_evenly(total: int, n: int) -> list[int]:
    base, extra = divmod(total, n)
    return [base + 1 if i < extra else base for i in range(n)]

assert split_evenly(1000, 3) == [334, 333, 333] and sum(split_evenly(1000, 3)) == 1000
```

### Thread-safety in LLD answers

- Name the race ("two gates pick the same free spot").
- Simplest fix: one lock in the owning service around check + act.
- Better throughput: per-entity locks (per show, per account) — acquire multiple in a fixed order.
- Multi-server: in-process locks don't work → DB conditional updates / unique constraints.
- Details and patterns: [concurrency part](concurrency.md#concurrency-what-gets-asked).


## Design patterns

For each: **intent → when it shows up in LLD → code**. All blocks run.

### Creational

**Singleton** — exactly one instance (logger registry, config). In most designs the better answer is to create one object at startup and pass it to whoever needs it (dependency injection): it's just as "single", and tests can pass a fake. In Python, a module-level instance (`config = Config()` in `config.py`) is the idiomatic singleton, because a module is imported once. Interviewers still ask for the thread-safe class version; it's built and tested in [Problem: Thread-safe singleton](concurrency.md#problem-thread-safe-singleton).

**Factory method / simple factory** — create the right subtype from input; callers don't know concrete classes.

```python
from abc import ABC, abstractmethod

class Notification(ABC):
    @abstractmethod
    def send(self, msg: str) -> str: ...

class Email(Notification):
    def send(self, msg): return f"email:{msg}"

class Sms(Notification):
    def send(self, msg): return f"sms:{msg}"

class NotificationFactory:
    _registry: dict[str, type[Notification]] = {"email": Email, "sms": Sms}

    @classmethod
    def register(cls, kind: str, klass: type[Notification]) -> None:
        cls._registry[kind] = klass                 # extend without editing create()

    @classmethod
    def create(cls, kind: str) -> Notification:
        try:
            return cls._registry[kind]()
        except KeyError:
            raise ValueError(f"unknown channel {kind}") from None

class Push(Notification):
    def send(self, msg): return f"push:{msg}"

NotificationFactory.register("push", Push)
assert NotificationFactory.create("push").send("hi") == "push:hi"
```

**Abstract factory** — create *families* of related objects that must match (UI theme: dark button + dark checkbox; cloud provider: AWS storage + AWS queue).

```python
class DarkButton:
    def render(self): return "dark-button"
class DarkCheckbox:
    def render(self): return "dark-checkbox"
class LightButton:
    def render(self): return "light-button"
class LightCheckbox:
    def render(self): return "light-checkbox"

class DarkTheme:
    def button(self): return DarkButton()
    def checkbox(self): return DarkCheckbox()

class LightTheme:
    def button(self): return LightButton()
    def checkbox(self): return LightCheckbox()

def build_form(theme):                    # never mixes families
    return [theme.button().render(), theme.checkbox().render()]

assert build_form(DarkTheme()) == ["dark-button", "dark-checkbox"]
```

**Builder** — construct complex objects step by step with many optional parts; validate at `build()`.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    headers: tuple
    body: str | None
    timeout: float

class RequestBuilder:
    def __init__(self, url: str):
        self._url, self._method, self._headers = url, "GET", []
        self._body, self._timeout = None, 5.0

    def method(self, m: str): self._method = m; return self
    def header(self, k: str, v: str): self._headers.append((k, v)); return self
    def body(self, b: str): self._body = b; return self
    def timeout(self, t: float): self._timeout = t; return self

    def build(self) -> HttpRequest:
        if self._method == "GET" and self._body is not None:
            raise ValueError("GET cannot have a body")
        return HttpRequest(self._method, self._url, tuple(self._headers), self._body, self._timeout)

req = RequestBuilder("/orders").method("POST").header("Idempotency-Key", "k1").body("{}").build()
assert req.method == "POST" and req.headers == (("Idempotency-Key", "k1"),)
```

**Prototype** — create new objects by copying an existing configured one (`copy.deepcopy`), e.g., cloning a document template or a game unit.

```python
import copy

class Template:
    def __init__(self, sections): self.sections = sections
    def clone(self): return copy.deepcopy(self)

base = Template(["header", "footer"])
doc = base.clone(); doc.sections.append("body")
assert base.sections == ["header", "footer"]           # original untouched
```

### Structural

**Adapter** — make an incompatible interface fit the one your code expects (wrapping third-party SDKs).

```python
class LegacySmsApi:                          # third-party, can't change
    def send_text(self, phone_number, text_body): return f"legacy:{phone_number}:{text_body}"

class SmsSender:                             # what our code expects
    def send(self, to: str, msg: str) -> str: raise NotImplementedError

class LegacySmsAdapter(SmsSender):
    def __init__(self, api: LegacySmsApi): self._api = api
    def send(self, to, msg): return self._api.send_text(phone_number=to, text_body=msg)

assert LegacySmsAdapter(LegacySmsApi()).send("99", "hi") == "legacy:99:hi"
```

**Decorator** — add responsibilities by wrapping an object with the same interface; stack wrappers (pizza toppings, logging/retry/caching around a service).

```python
class DataSource:
    def __init__(self): self.calls = 0
    def read(self, key): self.calls += 1; return f"value:{key}"

class CachingSource:                         # same interface, wraps another source
    def __init__(self, inner): self.inner, self.cache = inner, {}
    def read(self, key):
        if key not in self.cache:
            self.cache[key] = self.inner.read(key)
        return self.cache[key]

class LoggingSource:
    def __init__(self, inner): self.inner, self.log = inner, []
    def read(self, key):
        self.log.append(key)
        return self.inner.read(key)

raw = DataSource()
src = LoggingSource(CachingSource(raw))      # stack: logging → caching → raw
src.read("a"); src.read("a")
assert raw.calls == 1 and src.log == ["a", "a"]
```

**Facade** — one simple entry point over a complex subsystem.

```python
class Inventory:
    def reserve(self, sku): return f"reserved {sku}"
class Payments:
    def charge(self, amt): return f"charged {amt}"
class Shipping:
    def schedule(self, sku): return f"shipping {sku}"

class CheckoutFacade:
    def __init__(self):
        self.inv, self.pay, self.ship = Inventory(), Payments(), Shipping()
    def buy(self, sku, amount):              # callers don't orchestrate 3 subsystems
        return [self.inv.reserve(sku), self.pay.charge(amount), self.ship.schedule(sku)]

assert CheckoutFacade().buy("tee", 500)[1] == "charged 500"
```

**Proxy** — a stand-in that controls access: lazy loading, access control, caching, remote calls.

```python
class Image:
    def __init__(self, path):
        self.path = path
        self.loaded = True                   # imagine expensive disk read
    def show(self): return f"showing {self.path}"

class LazyImage:                             # virtual proxy: load on first use
    def __init__(self, path): self.path, self._real = path, None
    def show(self):
        if self._real is None:
            self._real = Image(self.path)
        return self._real.show()

class ProtectedImage:                        # protection proxy
    def __init__(self, img, user_role): self.img, self.role = img, user_role
    def show(self):
        if self.role != "admin":
            raise PermissionError("admins only")
        return self.img.show()

lazy = LazyImage("a.png")
assert lazy._real is None and lazy.show() == "showing a.png"
try:
    ProtectedImage(lazy, "guest").show(); assert False
except PermissionError:
    pass
```

**Composite** — treat a tree of objects uniformly (file/folder, menu/submenu, org chart).

```python
class File:
    def __init__(self, name, size): self.name, self._size = name, size
    def size(self): return self._size

class Folder:
    def __init__(self, name): self.name, self.children = name, []
    def add(self, node): self.children.append(node); return self
    def size(self): return sum(c.size() for c in self.children)   # same method as File

root = Folder("root").add(File("a", 10)).add(Folder("sub").add(File("b", 5)))
assert root.size() == 15
```

**Bridge** — split an abstraction from its implementation so both vary independently (shapes × renderers, notifications × channels) instead of a class per combination.

```python
class Renderer:
    def circle(self, r): raise NotImplementedError
class SvgRenderer(Renderer):
    def circle(self, r): return f"<circle r={r}>"
class CanvasRenderer(Renderer):
    def circle(self, r): return f"ctx.arc({r})"

class Circle:                                # abstraction holds an implementation
    def __init__(self, r, renderer: Renderer): self.r, self.renderer = r, renderer
    def draw(self): return self.renderer.circle(self.r)

assert Circle(2, SvgRenderer()).draw() == "<circle r=2>"
assert Circle(2, CanvasRenderer()).draw() == "ctx.arc(2)"
```

**Flyweight** — share immutable intrinsic state among many objects to save memory (glyphs in an editor, tree types in a game, seat types in a stadium).

```python
from functools import lru_cache

class SeatType:                              # shared, immutable
    def __init__(self, name, price): self.name, self.price = name, price

@lru_cache(maxsize=None)
def seat_type(name: str, price: int) -> SeatType:
    return SeatType(name, price)

seats = [(row, col, seat_type("GOLD", 300)) for row in range(100) for col in range(100)]
assert len({id(t) for _, _, t in seats}) == 1   # 10,000 seats share one SeatType
```

### Behavioral

**Strategy** — interchangeable algorithms behind one interface (pricing, discount, assignment, split type, rate-limit algorithm). In Python a callable often suffices.

```python
from typing import Callable

PricingStrategy = Callable[[int], int]           # hours -> amount

def hourly(rate): return lambda hours: hours * rate
def flat(amount): return lambda hours: amount
# strategies compose
def capped(inner, cap): return lambda hours: min(cap, inner(hours))

class ParkingFee:
    def __init__(self, strategy: PricingStrategy): self.strategy = strategy
    def fee(self, hours): return self.strategy(hours)

assert ParkingFee(hourly(40)).fee(3) == 120
assert ParkingFee(capped(hourly(40), 100)).fee(3) == 100
```

**Observer** — publishers notify subscribers about events without knowing them (notifications, UI updates, stock alerts).

```python
from collections import defaultdict

class EventBus:
    def __init__(self): self._subs = defaultdict(list)
    def subscribe(self, event: str, handler) -> None: self._subs[event].append(handler)
    def unsubscribe(self, event: str, handler) -> None: self._subs[event].remove(handler)
    def publish(self, event: str, payload) -> None:
        for handler in list(self._subs[event]):   # copy: handlers may unsubscribe
            handler(payload)

bus, got = EventBus(), []
email = lambda p: got.append(("email", p))
bus.subscribe("order_shipped", email)
bus.subscribe("order_shipped", lambda p: got.append(("sms", p)))
bus.publish("order_shipped", 42)
bus.unsubscribe("order_shipped", email)
bus.publish("order_shipped", 43)
assert got == [("email", 42), ("sms", 42), ("sms", 43)]
```

**State** — behavior depends on the current state; each state is an object that handles actions and decides the next state (vending machine, ATM, order lifecycle, traffic light). Replaces big `if state == ...` blocks in every method.

```python
class InvalidAction(Exception): ...

class DocState:
    def submit(self, doc): raise InvalidAction(f"{type(self).__name__}: submit")
    def approve(self, doc): raise InvalidAction(f"{type(self).__name__}: approve")
    def reject(self, doc): raise InvalidAction(f"{type(self).__name__}: reject")

class Draft(DocState):
    def submit(self, doc): doc.state = InReview()

class InReview(DocState):
    def approve(self, doc): doc.state = Published()
    def reject(self, doc): doc.state = Draft()

class Published(DocState):
    pass

class Document:
    def __init__(self): self.state = Draft()
    def submit(self): self.state.submit(self)
    def approve(self): self.state.approve(self)
    def reject(self): self.state.reject(self)

d = Document(); d.submit(); d.reject(); d.submit(); d.approve()
assert isinstance(d.state, Published)
try:
    d.submit(); assert False
except InvalidAction:
    pass
```
Lighter alternative for simple lifecycles: an enum + a transition table (`ALLOWED[current] = {next states}`) — used in several problems below. Use full State classes when each state has different *behavior*, not just different allowed transitions.

**Command** — wrap an action as an object (with `execute`/`undo`): undo/redo, macro recording, job queues.

```python
class Editor:
    def __init__(self): self.text = ""

class InsertCommand:
    def __init__(self, editor, s): self.editor, self.s = editor, s
    def execute(self): self.editor.text += self.s
    def undo(self): self.editor.text = self.editor.text[: len(self.editor.text) - len(self.s)]

class History:
    def __init__(self): self.done, self.undone = [], []
    def run(self, cmd): cmd.execute(); self.done.append(cmd); self.undone.clear()
    def undo(self):
        cmd = self.done.pop(); cmd.undo(); self.undone.append(cmd)
    def redo(self):
        cmd = self.undone.pop(); cmd.execute(); self.done.append(cmd)

ed, h = Editor(), History()
h.run(InsertCommand(ed, "Hello")); h.run(InsertCommand(ed, " World"))
h.undo(); assert ed.text == "Hello"
h.redo(); assert ed.text == "Hello World"
h.run(InsertCommand(ed, "")); h.undo(); assert ed.text == "Hello World"   # empty insert
```

**Chain of Responsibility** — pass a request along handlers until one handles it (log levels, approval workflows, middleware, ATM note dispensing).

```python
class Handler:
    def __init__(self, nxt=None): self.nxt = nxt
    def handle(self, request):
        return self.nxt.handle(request) if self.nxt else "rejected"

class AuthCheck(Handler):
    def handle(self, req):
        return "401" if not req.get("user") else super().handle(req)

class RateCheck(Handler):
    def handle(self, req):
        return "429" if req.get("count", 0) > 100 else super().handle(req)

class Endpoint(Handler):
    def handle(self, req): return "200"

pipeline = AuthCheck(RateCheck(Endpoint()))
assert pipeline.handle({}) == "401"
assert pipeline.handle({"user": "u", "count": 500}) == "429"
assert pipeline.handle({"user": "u"}) == "200"
```

**Template method** — fixed algorithm skeleton in a base class; subclasses fill in steps.

```python
from abc import ABC, abstractmethod

class Report(ABC):
    def generate(self) -> str:                 # the fixed skeleton
        return "\n".join([self.header(), *self.rows(), self.footer()])
    def header(self): return "REPORT"
    def footer(self): return "END"
    @abstractmethod
    def rows(self) -> list[str]: ...

class SalesReport(Report):
    def rows(self): return ["tee,2", "mug,1"]

assert SalesReport().generate() == "REPORT\ntee,2\nmug,1\nEND"
```

**Iterator** — traverse a collection without exposing its internals (paginated results, tree traversal).

```python
class Paginated:
    def __init__(self, fetch_page): self.fetch_page = fetch_page
    def __iter__(self):
        page = 0
        while items := self.fetch_page(page):
            yield from items
            page += 1

data = list(range(7))
pages = Paginated(lambda p: data[p * 3:(p + 1) * 3])
assert list(pages) == data
```

**Mediator** — objects communicate through a central mediator instead of referencing each other (chat room, air traffic control, UI form widgets).

```python
class ChatRoom:
    def __init__(self): self.users = {}
    def join(self, user): self.users[user.name] = user; user.room = self
    def send(self, sender, to, msg): self.users[to].inbox.append((sender, msg))

class User:
    def __init__(self, name): self.name, self.inbox, self.room = name, [], None
    # no direct reference to `to`
    def send(self, to, msg): self.room.send(self.name, to, msg)

room, a, b = ChatRoom(), User("a"), User("b")
room.join(a); room.join(b); a.send("b", "hi")
assert b.inbox == [("a", "hi")]
```

**Memento** — capture and restore an object's state without exposing internals (undo snapshots, game save).

```python
class TextBox:
    def __init__(self): self._text = ""
    def type(self, s): self._text += s
    def save(self): return ("memento", self._text)          # opaque snapshot
    def restore(self, m): self._text = m[1]
    @property
    def text(self): return self._text

box = TextBox(); box.type("hello"); snap = box.save(); box.type(" world")
box.restore(snap)
assert box.text == "hello"
```

**Visitor** — add operations over a fixed set of element types without changing them (exporting a document tree to HTML/Markdown, computing taxes over different item types).

```python
class Book:
    def __init__(self, price): self.price = price
    def accept(self, v): return v.visit_book(self)

class Food:
    def __init__(self, price): self.price = price
    def accept(self, v): return v.visit_food(self)

class TaxVisitor:                       # new operation = new visitor, items unchanged
    def visit_book(self, b): return b.price * 5 // 100
    def visit_food(self, f): return 0

items = [Book(1000), Food(500)]
assert sum(i.accept(TaxVisitor()) for i in items) == 50
```

### Other patterns that appear in LLD answers

- **Repository:** a collection-like interface over storage (`OrderRepository.get/save/find_by_user`). Services don't know if it's a dict or a DB.
- **Specification / filter objects:** composable predicates for search (`ByAuthor("x") & Available()`).
- **Null object:** a do-nothing implementation instead of `None` checks (`NoDiscount`, `NullLogger`).
- **Object pool:** reuse expensive objects (DB connections) — built in [Problem: Connection pool](concurrency.md#problem-connection-pool).
- **Producer–consumer, thread pool, read-write lock:** concurrency patterns — see the [concurrency part](concurrency.md#concurrency-what-gets-asked).

```python
class Spec:
    def __init__(self, pred): self.pred = pred
    def __call__(self, x): return self.pred(x)
    def __and__(self, other): return Spec(lambda x: self(x) and other(x))
    def __or__(self, other): return Spec(lambda x: self(x) or other(x))
    def __invert__(self): return Spec(lambda x: not self(x))

books = [{"author": "a", "available": True}, {"author": "a", "available": False}, {"author": "b", "available": True}]
by_a = Spec(lambda b: b["author"] == "a")
available = Spec(lambda b: b["available"])
assert [b for b in books if (by_a & available)(b)] == [books[0]]
assert len([b for b in books if (~by_a | ~available)(b)]) == 2
```

### Pattern quick-pick table

| If the problem says… | Reach for |
|---|---|
| "different pricing / discount / assignment / split rules" | Strategy |
| "notify users / update display when X changes" | Observer |
| "machine/lifecycle with states; actions valid only in some states" | State (or enum + transition table) |
| "create objects by type string / config" | Factory (+ registry) |
| "many optional parameters" | Builder |
| "undo/redo, queue actions" | Command (+ Memento) |
| "request passes through levels/handlers" | Chain of Responsibility |
| "tree of items treated uniformly" | Composite |
| "wrap a third-party API" | Adapter |
| "add features on top without subclassing" | Decorator |
| "simplify a complex subsystem" | Facade |
| "only one instance" | Singleton (or inject one instance) |


## Machine-coding: layout, errors, tests

### Project layout (90-minute round)

```
app/
  models/          # dataclasses + enums (Order, Item, OrderStatus)
  strategies/      # interchangeable policies (pricing, assignment)
  repositories/    # in-memory stores behind small interfaces
  services/        # business logic; enforces invariants
  exceptions.py    # DomainError, NotFound, InvalidState, ...
  main.py          # demo driver / command parser
tests/
  test_services.py
```

- In-memory repositories behind an interface → "swap for a DB" is one class.
- Parse commands in `main.py`; keep business logic free of I/O and parsing.
- If the problem gives a command format (`ADD_USER u1 ...`), write a tiny dispatcher: `{"ADD_USER": service.add_user, ...}`.

### Repository example

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class User:
    id: str
    name: str

class UserRepository(ABC):
    @abstractmethod
    def get(self, user_id: str) -> User: ...
    @abstractmethod
    def save(self, user: User) -> None: ...

class InMemoryUserRepository(UserRepository):
    def __init__(self): self._rows: dict[str, User] = {}
    def get(self, user_id):
        if user_id not in self._rows:
            raise KeyError(user_id)
        return self._rows[user_id]
    def save(self, user): self._rows[user.id] = user

repo = InMemoryUserRepository(); repo.save(User("u1", "Asha"))
assert repo.get("u1").name == "Asha"
```

### Testing in the round

```python
import unittest

class Wallet:
    def __init__(self): self.balance = 0
    def add(self, amt):
        if amt <= 0: raise ValueError("positive only")
        self.balance += amt

class WalletTest(unittest.TestCase):
    def test_add(self):
        w = Wallet(); w.add(10)
        self.assertEqual(w.balance, 10)

    def test_rejects_non_positive_and_keeps_state(self):
        w = Wallet()
        with self.assertRaises(ValueError):
            w.add(0)
        self.assertEqual(w.balance, 0)

result = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromTestCase(WalletTest))
assert result.wasSuccessful()
```

What to test: each strategy alone; invalid transitions; boundaries (exact hour, empty cart, full lot); **failed operations leave state unchanged**; idempotent repeats.


## Follow-up questions in every LLD round

| Question | Short answer |
|---|---|
| "How would you add a new X type?" | Point to the interface/strategy: one new class, no edits to existing logic (OCP). |
| "What if two users do this at the same time?" | Name the check-then-act race; lock the critical section (or per-entity locks); in a DB, conditional update / unique constraint. |
| "How would you persist this?" | Repositories behind an interface; swap in-memory for a DB-backed one; transactions where invariants span rows. |
| "How do you test it?" | Inject clock and strategies; unit test each strategy; test invalid transitions and that failed operations leave state unchanged. |
| "Why not inheritance here?" | The variation is a policy, not a type with different identity; composition avoids subclass explosion (`WeekendTruckLot`…). |
| "Why this pattern?" | Name the problem it solves in *this* design and the change it makes cheap. |
| "What's the complexity?" | Give it per operation; mention the data structure that makes the hot path fast (heap for free spots, hashmap + list for LRU, bisect for intervals). |
| "How would it scale to many servers?" | In-process locks stop working; move state to a DB/Redis, use conditional updates, and idempotency for retries. |
