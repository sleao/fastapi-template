"""Where a new module is connected to the app: one edit per list of modules.

This is the "Adding a new module" checklist of CLAUDE.md as data. A wiring
point added to the app gets its marker there and its edit here.
"""

from __future__ import annotations

from scaffold.wiring import Edit, MarkerInsertion, TopImport

BACKEND_EDITS: list[Edit] = [
    # ORM mappings load before any session opens.
    MarkerInsertion(
        "src/api/shared/infrastructure/database.py",
        "orm",
        "import api.[[module]].adapters.orm  # noqa: F401",
    ),
    # The unit of work holds every module's repositories.
    MarkerInsertion(
        "src/api/shared/infrastructure/unit_of_work.py",
        "uow-type-imports",
        "from api.[[module]].adapters.repositories import Abstract[[Entity]]Repository",
    ),
    MarkerInsertion(
        "src/api/shared/infrastructure/unit_of_work.py",
        "uow-slots",
        '[[module]]_[[entities]]: "Abstract[[Entity]]Repository"',
    ),
    MarkerInsertion(
        "src/api/shared/infrastructure/unit_of_work.py",
        "uow-imports",
        "from api.[[module]].adapters.repositories import SqlAlchemy[[Entity]]Repository",
    ),
    MarkerInsertion(
        "src/api/shared/infrastructure/unit_of_work.py",
        "uow-repositories",
        "self.[[module]]_[[entities]] = SqlAlchemy[[Entity]]Repository(self._session)",
    ),
    # The composition root mounts the router and gathers the event handlers.
    TopImport(
        "src/api/entrypoints/main.py",
        "from api.[[module]].entrypoints.api import router as [[module]]_router",
    ),
    MarkerInsertion(
        "src/api/entrypoints/main.py",
        "routers",
        "app.include_router([[module]]_router)",
    ),
    TopImport(
        "src/api/entrypoints/eventing.py",
        "from api.[[module]].entrypoints.event_handlers import events as [[module]]_events",
    ),
    MarkerInsertion("src/api/entrypoints/eventing.py", "event-handlers", "[[module]]_events,"),
    TopImport(
        "src/api/entrypoints/settings.py",
        "from api.[[module]].settings import [[Module]]Settings",
    ),
    MarkerInsertion(
        "src/api/entrypoints/settings.py",
        "settings",
        "@lru_cache\n"
        "def get_[[module]]_settings() -> [[Module]]Settings:  # pragma: no cover\n"
        "    return [[Module]]Settings()\n"
        "\n"
        "\n",
    ),
    MarkerInsertion(
        "src/api/shared/domain/identifiers.py",
        "ids",
        "[[Entity]]Id: TypeAlias = UUID",
    ),
    # The import-linter contracts list every module.
    MarkerInsertion("pyproject.toml", "independence", '"api.[[module]]",'),
    MarkerInsertion("pyproject.toml", "layers", '"api.[[module]]",'),
    MarkerInsertion("pyproject.toml", "pure-domain", '"api.[[module]].domain",'),
    MarkerInsertion(
        "pyproject.toml", "framework-free-service-layer", '"api.[[module]].service_layer",'
    ),
    MarkerInsertion("pyproject.toml", "no-task-queue", '"api.[[module]]",'),
    # Tests: the in-memory repository on the fake unit of work, and a factory.
    TopImport(
        "tests/fakes.py",
        "from api.[[module]].adapters.repositories import Abstract[[Entity]]Repository\n"
        "from api.[[module]].domain.models import [[Entity]]",
    ),
    MarkerInsertion(
        "tests/fakes.py",
        "fake-repositories",
        "class Fake[[Entity]]Repository(Abstract[[Entity]]Repository):\n"
        "    def __init__(self, [[entities]]: list[[[Entity]]] | None = None) -> None:\n"
        "        self._by_id: dict[UUID, [[Entity]]] = {\n"
        "            [[entity]].id: [[entity]] for [[entity]] in ([[entities]] or [])\n"
        "        }\n"
        "\n"
        "    async def get_by_id(self, [[entity]]_id: UUID) -> [[Entity]] | None:\n"
        "        [[entity]] = self._by_id.get([[entity]]_id)\n"
        "        return [[entity]] if [[entity]] and [[entity]].deleted_at is None else None\n"
        "\n"
        "    async def add(self, [[entity]]: [[Entity]]) -> [[Entity]]:\n"
        "        self._by_id[[[entity]].id] = [[entity]]\n"
        "        return [[entity]]\n"
        "\n"
        "    async def update(self, entity: [[Entity]], patch: dict) -> [[Entity]]:\n"
        "        entity.apply_patch(patch)\n"
        "        return entity\n"
        "\n"
        "    async def soft_delete(self, entity: [[Entity]]) -> None:\n"
        "        entity.deleted_at = utcnow()\n"
        "\n"
        "    async def list_page(\n"
        "        self, *, search: str | None, limit: int, offset: int\n"
        "    ) -> tuple[list[[[Entity]]], int]:\n"
        "        rows = [row for row in self._by_id.values() if row.deleted_at is None]\n"
        "        if search:\n"
        "            rows = [row for row in rows if search.lower() in row.name.lower()]\n"
        "        rows.sort(key=lambda row: (row.name.lower(), str(row.id)))\n"
        "        return rows[offset : offset + limit], len(rows)\n"
        "\n"
        "\n",
    ),
    MarkerInsertion(
        "tests/fakes.py",
        "fake-uow-parameters",
        "[[entities]]: list[[[Entity]]] | None = None,",
    ),
    MarkerInsertion(
        "tests/fakes.py",
        "fake-uow-repositories",
        "self.[[module]]_[[entities]] = Fake[[Entity]]Repository([[entities]])",
    ),
    TopImport("tests/factory.py", "from api.[[module]].domain.models import [[Entity]]"),
    MarkerInsertion(
        "tests/factory.py",
        "factories",
        "def create_[[entity]](\n"
        '    *, name: str = "Example [[entity_label]]", description: str | None = None\n'
        ") -> [[Entity]]:\n"
        "    return [[Entity]](name=name, description=description)\n"
        "\n"
        "\n",
    ),
]

WEB_EDITS: list[Edit] = [
    MarkerInsertion(
        "web/src/app/app-shell.tsx",
        "nav",
        '{ to: "/[[entities_kebab]]", label: "[[Entities_label]]" },',
    ),
    MarkerInsertion(
        "web/src/test/msw/handlers.ts",
        "msw-handlers",
        'http.get("*/api/v1/[[entities_kebab]]", () =>\n'
        "  HttpResponse.json({ items: [], meta: buildPageMeta(0) }),\n"
        "),",
    ),
    MarkerInsertion(
        "web/src/test/fixtures.ts",
        "fixtures",
        'type [[Entity]]Dto = components["schemas"]["[[Entity]]Response"];\n'
        "\n"
        "export function build[[Entity]]Dto(overrides: Partial<[[Entity]]Dto> = {}): [[Entity]]Dto {\n"
        "  return {\n"
        "    id: crypto.randomUUID(),\n"
        '    name: "Example [[entity_label]]",\n'
        "    description: null,\n"
        "    ...overrides,\n"
        "  };\n"
        "}\n"
        "\n",
    ),
]
