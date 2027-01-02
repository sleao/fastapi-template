"""Every spelling of a module's names, from what the user typed."""

from __future__ import annotations

import pytest

from scaffold.names import InvalidNameError, ModuleNames, pluralize, with_article


class TestPluralize:
    @pytest.mark.parametrize(
        ("singular", "plural"),
        [
            ("reservation", "reservations"),
            ("category", "categories"),
            ("box", "boxes"),
            ("batch", "batches"),
            ("day", "days"),
            ("stock_item", "stock_items"),
        ],
    )
    def test_common_english_plurals(self, singular: str, plural: str) -> None:
        assert pluralize(singular) == plural


class TestWithArticle:
    @pytest.mark.parametrize(
        ("entity", "named"),
        [("reservation", "a_reservation"), ("order", "an_order"), ("user", "a_user")],
    )
    def test_a_step_names_one_with_its_article(self, entity: str, named: str) -> None:
        assert with_article(entity) == named


class TestModuleNames:
    def test_multiword_names_get_every_spelling(self) -> None:
        tokens = ModuleNames.parse("stock_control", "stock_item").tokens()

        assert tokens["Entity"] == "StockItem"
        assert tokens["entityCamel"] == "stockItem"
        assert tokens["entities_kebab"] == "stock-items"
        assert tokens["Entities_label"] == "Stock items"
        assert tokens["module_kebab"] == "stock-control"
        assert tokens["MODULE"] == "STOCK_CONTROL"
        assert tokens["a_entity"] == "a_stock_item"

    def test_plural_override(self) -> None:
        assert ModuleNames.parse("people", "person", "people").entities == "people"

    @pytest.mark.parametrize(
        ("module", "entity", "plural"),
        [
            ("Bookings", "reservation", None),
            ("bookings", "stock-item", None),
            ("shared", "thing", None),
            ("bookings", "sheep", "sheep"),
        ],
    )
    def test_rejects_unusable_names(self, module: str, entity: str, plural: str | None) -> None:
        with pytest.raises(InvalidNameError):
            ModuleNames.parse(module, entity, plural)
