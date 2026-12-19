# Design: SOLID, DRY, KISS, YAGNI

Principles serve change: apply one when it makes the next change cheaper. Adding a class
or a layer "for SOLID" that has one implementation and one caller makes code worse.

## SOLID

- Single responsibility: a class or function has one reason to change. Split code that
  mixes input and output, business rules and formatting.
- Open/closed: add a case by adding code (a `dict` registry, a `Protocol`
  implementation, a new `match` arm in one place), not by editing every caller.
- Liskov substitution: a subclass accepts everything its base accepts and returns what the
  base promises. An override that raises `NotImplementedError` means the hierarchy is wrong.
- Interface segregation: define small `Protocol` types next to the code that uses them,
  with only the methods it calls.
- Dependency inversion: business logic receives its clients, clocks and repositories as
  parameters typed with a `Protocol`. It never constructs them or reads globals.

```python
class RateSource(Protocol):
    async def rate(self, currency: str) -> Decimal: ...


class PriceConverter:
    """Convert prices with rates from any source."""

    __slots__: tuple[str, ...] = ("_rates",)

    def __init__(self, rates: RateSource) -> None:
        self._rates: RateSource = rates

    async def convert(self, amount: Decimal, currency: str) -> Decimal:
        """Convert an amount to the given currency."""
        return amount * await self._rates.rate(currency)
```

## Simplicity

- KISS: prefer a function to a class, a class to a hierarchy, data to code.
- YAGNI: no parameters, hooks or base classes for needs nobody has stated.
- DRY applies to knowledge, not to lines. Extract a rule that must change in one place.
  Leave two similar lines that change for different reasons.
- Composition over inheritance. Inherit only for a true "is a" relation or a framework.
- Law of Demeter: talk to direct collaborators, avoid `a.b.c.d()` chains.
- Command-query separation: a function changes state or returns data, rarely both.
- Fail fast: validate at the boundary, then trust typed values inside.
- Make illegal states unrepresentable: enums, unions and frozen dataclasses over flags.

## Structure

- Dependencies point inward: handlers call services, services call domain code. Domain
  code imports neither the web framework nor the database driver.
- Keep side effects at the edges and the core pure, so tests need no mocks.
- At most 7 parameters (group related ones in a dataclass) and 20 public methods per
  class. The validator reports both as `many_parameters` and `large_class`.
