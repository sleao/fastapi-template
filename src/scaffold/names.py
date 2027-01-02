"""Every spelling of a new module's names, derived from what the user typed.

``just new-module bookings reservation`` yields ``bookings`` (the Python
package), ``Reservation`` (the aggregate class), ``reservations`` (the table),
``/reservations`` (the URL), ``reservation-form.tsx`` (a web file), and so on.
Templates name them as ``[[token]]``; ``tokens()`` maps every token to its value.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SNAKE_CASE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")

# Packages under src/api that are wiring, or modules the template already uses.
RESERVED_MODULES = frozenset({"shared", "entrypoints", "eventing", "api", "tests", "scaffold"})


class InvalidNameError(ValueError):
    """A name the generator can't use; the message says why."""


def pluralize(word: str) -> str:
    """English plural for the common cases; pass ``--plural`` for the rest."""
    if re.search(r"[^aeiou]y$", word):
        return word[:-1] + "ies"
    if re.search(r"(s|x|z|ch|sh)$", word):
        return word + "es"
    return word + "s"


def with_article(snake: str) -> str:
    """``a_reservation``, ``an_order``: how a test step names one (``given.an_order()``).

    By spelling, not sound: ``a_user`` and ``an_item``; ``an_hour`` is ``a_hour``.
    """
    return ("an_" if snake[0] in "aeio" else "a_") + snake


def _words(snake: str) -> list[str]:
    return snake.split("_")


def _pascal(snake: str) -> str:
    return "".join(word.capitalize() for word in _words(snake))


def _camel(snake: str) -> str:
    first, *rest = _words(snake)
    return first + "".join(word.capitalize() for word in rest)


def _kebab(snake: str) -> str:
    return "-".join(_words(snake))


def _label(snake: str) -> str:
    return " ".join(_words(snake))


@dataclass(frozen=True, slots=True)
class ModuleNames:
    module: str
    entity: str
    entities: str

    @classmethod
    def parse(cls, module: str, entity: str, plural: str | None = None) -> ModuleNames:
        entities = plural or pluralize(entity)
        for role, value in (("module", module), ("entity", entity), ("plural", entities)):
            if not SNAKE_CASE.match(value):
                raise InvalidNameError(f"{role} {value!r} must be snake_case, like price_list")
        if module in RESERVED_MODULES:
            raise InvalidNameError(f"module {module!r} is reserved")
        if entity == entities:
            raise InvalidNameError(f"entity {entity!r} and its plural must differ; pass --plural")
        return cls(module=module, entity=entity, entities=entities)

    def tokens(self) -> dict[str, str]:
        """What each ``[[token]]`` in a template becomes."""
        return {
            "module": self.module,
            "Module": _pascal(self.module),
            "MODULE": self.module.upper(),
            "module_kebab": _kebab(self.module),
            "entity": self.entity,
            "Entity": _pascal(self.entity),
            "ENTITY": self.entity.upper(),
            "a_entity": with_article(self.entity),
            "entityCamel": _camel(self.entity),
            "entity_kebab": _kebab(self.entity),
            "entity_label": _label(self.entity),
            "Entity_label": _label(self.entity).capitalize(),
            "entities": self.entities,
            "Entities": _pascal(self.entities),
            "entitiesCamel": _camel(self.entities),
            "entities_kebab": _kebab(self.entities),
            "entities_label": _label(self.entities),
            "Entities_label": _label(self.entities).capitalize(),
        }
