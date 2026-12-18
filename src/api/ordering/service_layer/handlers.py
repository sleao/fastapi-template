"""Ordering's reactions to other modules' events.

``on_product_discontinued`` handles **catalog**'s public ``ProductDiscontinued``
inline: ``(event, unit_of_work)``, after catalog's commit, in a transaction of
its own that also records that ordering handled the event. It may run again for
the same event only if that transaction didn't commit.
"""

from __future__ import annotations

import logging

from api.catalog.domain.events.public import ProductDiscontinued
from api.shared.infrastructure.unit_of_work import AbstractUnitOfWork

logger = logging.getLogger(__name__)


async def on_product_discontinued(
    event: ProductDiscontinued, unit_of_work: AbstractUnitOfWork
) -> None:
    # A real handler might flag or cancel the open orders for the product,
    # through ``unit_of_work.ordering_orders``. Here it records the reaction.
    _ = unit_of_work
    logger.info("ordering observed ProductDiscontinued for product %s", event.product_id)
