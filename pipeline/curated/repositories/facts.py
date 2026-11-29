from typing import TYPE_CHECKING

import sqlalchemy as sa

from pipeline.curated.enums import PeriodType
from pipeline.curated.models import Fact
from pipeline.curated.types import FactDetails

if TYPE_CHECKING:
    from datetime import date

    from sqlalchemy.ext.asyncio import AsyncSession

    from pipeline.curated.types import (
        CompanyFactFilters,
        CompanyFactSortKey,
        ConceptFactSortKey,
        FactFilters,
    )
    from pipeline.pagination.types import PageRequest

# Both facts lists end with the newest period first,
# an instant fact (no `period_start`) after the durations ending the same day
PERIOD_ORDER = (Fact.period_end.desc(), Fact.period_start.desc().nulls_last())


def after_cursor(
    leading_key: sa.Tuple,
    after_leading_key: sa.Tuple,
    period_end: date,
    period_start: date | None,
) -> sa.ColumnElement[bool]:
    """Match the facts after the cursor.

    A fact is after it with a later leading key,
    or the same one and a later period in `PERIOD_ORDER`.

    A row compare cannot cover the period, since it never orders a null.
    After an instant fact only earlier period ends follow.
    After a duration fact a shorter one, or the instant ending the same day, follows too.
    """
    same_end_after: sa.ColumnElement[bool]
    if period_start is None:
        same_end_after = sa.false()
    else:
        same_end_after = sa.or_(Fact.period_start < period_start, Fact.period_start.is_(None))
    later_period = sa.or_(
        Fact.period_end < period_end, sa.and_(Fact.period_end == period_end, same_end_after)
    )
    return sa.or_(
        leading_key > after_leading_key, sa.and_(leading_key == after_leading_key, later_period)
    )


def filter_clauses(filters: FactFilters) -> list[sa.ColumnElement[bool]]:
    """Return the clauses of the filters both facts lists take, one per filter set."""
    clauses: list[sa.ColumnElement[bool]] = []
    if filters.unit is not None:
        clauses.append(Fact.unit == filters.unit)
    if filters.period_end_from is not None:
        clauses.append(Fact.period_end >= filters.period_end_from)
    if filters.period_end_to is not None:
        clauses.append(Fact.period_end <= filters.period_end_to)
    match filters.period_type:
        case PeriodType.INSTANT:
            clauses.append(Fact.period_start.is_(None))
        case PeriodType.DURATION:
            clauses.append(Fact.period_start.is_not(None))
        case None:
            pass
    if filters.form is not None:
        clauses.append(Fact.form == filters.form)
    return clauses


def company_filter_clauses(filters: CompanyFactFilters) -> list[sa.ColumnElement[bool]]:
    """Return the clauses of the filters only a company's facts list takes."""
    clauses: list[sa.ColumnElement[bool]] = []
    if filters.taxonomy is not None:
        clauses.append(Fact.taxonomy == filters.taxonomy)
    if filters.concept is not None:
        clauses.append(Fact.concept == filters.concept)
    return clauses


class PostgresFactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_company_facts(
        self, cik: int, filters: CompanyFactFilters, page: PageRequest[CompanyFactSortKey]
    ) -> list[FactDetails]:
        """Return up to `page.limit + 1` facts of the company after `page.after`.

        Sorted by taxonomy, concept and unit, then `PERIOD_ORDER`.
        The extra row tells `build_page` another page follows.
        """
        leading_key = sa.tuple_(Fact.taxonomy, Fact.concept, Fact.unit)
        query = (
            sa.select(Fact)
            .where(Fact.cik == cik, *filter_clauses(filters), *company_filter_clauses(filters))
            .order_by(Fact.taxonomy, Fact.concept, Fact.unit, *PERIOD_ORDER)
            .limit(page.limit + 1)
        )
        if page.after is not None:
            query = query.where(
                after_cursor(
                    leading_key,
                    sa.tuple_(page.after.taxonomy, page.after.concept, page.after.unit),
                    page.after.period_end,
                    page.after.period_start,
                )
            )
        return await self.fact_details(query)

    async def list_concept_facts(
        self,
        taxonomy: str,
        concept: str,
        filters: FactFilters,
        page: PageRequest[ConceptFactSortKey],
    ) -> list[FactDetails]:
        """Return up to `page.limit + 1` of the concept's facts after `page.after`.

        They span every company, sorted by CIK and unit, then `PERIOD_ORDER`.
        The extra row tells `build_page` another page follows.
        """
        leading_key = sa.tuple_(Fact.cik, Fact.unit)
        query = (
            sa.select(Fact)
            .where(Fact.taxonomy == taxonomy, Fact.concept == concept, *filter_clauses(filters))
            .order_by(Fact.cik, Fact.unit, *PERIOD_ORDER)
            .limit(page.limit + 1)
        )
        if page.after is not None:
            query = query.where(
                after_cursor(
                    leading_key,
                    sa.tuple_(page.after.cik, page.after.unit),
                    page.after.period_end,
                    page.after.period_start,
                )
            )
        return await self.fact_details(query)

    async def fact_details(self, query: sa.Select[Fact]) -> list[FactDetails]:
        """Run a query of facts, and return each as the `FactDetails` both lists serve."""
        facts = await self.session.scalars(query)
        return [FactDetails.model_validate(fact, from_attributes=True) for fact in facts]
