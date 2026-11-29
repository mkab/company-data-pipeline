from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from pipeline.cik import PaddedCik
from pipeline.curated.enums import PeriodType


@dataclass(frozen=True, order=True)
class ColumnShape:
    """A column as PostgreSQL's `information_schema.columns` describes it.

    Its type is PostgreSQL's name for it, such as `bigint`.
    """

    table: str
    column: str
    data_type: str
    is_nullable: bool

    def describe(self) -> str:
        nullability = "null" if self.is_nullable else "not null"
        return f"{self.table}.{self.column} {self.data_type} {nullability}"


class CompanyFilters(BaseModel):
    """The filters of the companies list, each one left out when `None`, and never empty."""

    ticker: str | None = Field(
        default=None, min_length=1, description="Companies listing this ticker, in any case"
    )
    is_tracked: bool | None = Field(default=None, description="Tracked companies, or the others")
    name: str | None = Field(
        default=None,
        min_length=1,
        description="Companies whose name starts with this, in any case",
    )


class CompanySortKey(BaseModel):
    """The companies list is sorted by CIK."""

    cik: int


class Ticker(BaseModel):
    ticker: str
    exchange: str | None


class CompanySummary(BaseModel):
    """A row of the companies list, with every ticker of the company embedded."""

    cik: PaddedCik
    name: str | None
    is_tracked: bool
    tickers: list[Ticker]

    def sort_key(self) -> CompanySortKey:
        return CompanySortKey(cik=self.cik)


class CompanyDetails(CompanySummary):
    """A company with the details only a tracked company has, `None` for the others."""

    entity_type: str | None
    sic: str | None
    sic_description: str | None
    fiscal_year_end: str | None
    state_of_incorporation: str | None


class FilingFilters(BaseModel):
    """The filters of a company's filings list, each one left out when `None`, and never empty."""

    form: str | None = Field(
        default=None, min_length=1, description="Filings of this form, such as `10-K`"
    )
    filed_from: date | None = Field(default=None, description="Filings filed on or after this day")
    filed_to: date | None = Field(default=None, description="Filings filed on or before this day")


class FilingSortKey(BaseModel):
    """The filings list is sorted by filing date, then accession number, both descending."""

    filing_date: date
    accession_number: str


class FilingDetails(BaseModel):
    """A filing, with every curated column."""

    cik: PaddedCik
    accession_number: str
    form: str | None
    filing_date: date
    report_date: date | None
    accepted_at: datetime | None
    primary_document: str | None
    is_xbrl: bool | None
    is_inline_xbrl: bool | None
    filing_url: str | None

    def sort_key(self) -> FilingSortKey:
        return FilingSortKey(filing_date=self.filing_date, accession_number=self.accession_number)


class ConceptSortKey(BaseModel):
    """The concepts list is sorted by taxonomy, then concept."""

    taxonomy: str
    concept: str


class ConceptDetails(BaseModel):
    """A concept, with every curated column."""

    taxonomy: str
    concept: str
    label: str | None
    description: str | None

    def sort_key(self) -> ConceptSortKey:
        return ConceptSortKey(taxonomy=self.taxonomy, concept=self.concept)


class FactFilters(BaseModel):
    """The filters both facts lists take, each one left out when `None`, and never empty.

    A concept's facts list takes these alone.
    """

    unit: str | None = Field(
        default=None, min_length=1, description="Facts in this unit, such as `USD`"
    )
    period_end_from: date | None = Field(
        default=None, description="Facts whose period ends on or after this day"
    )
    period_end_to: date | None = Field(
        default=None, description="Facts whose period ends on or before this day"
    )
    period_type: PeriodType | None = Field(
        default=None, description="Instant facts (a value at a date), or duration facts"
    )
    form: str | None = Field(
        default=None,
        min_length=1,
        description="Facts stated by a filing of this form, such as `10-K`",
    )


class CompanyFactFilters(FactFilters):
    """The filters of a company's facts list: both lists' filters, plus taxonomy and concept."""

    taxonomy: str | None = Field(
        default=None, min_length=1, description="Facts of this taxonomy, such as `us-gaap`"
    )
    concept: str | None = Field(
        default=None, min_length=1, description="Facts of this concept, such as `Revenues`"
    )


class CompanyFactSortKey(BaseModel):
    """A company's facts are sorted by taxonomy, concept and unit, then newest period first.

    Within a period end, `period_start` descending puts instant facts (no start) last.
    """

    taxonomy: str
    concept: str
    unit: str
    period_end: date
    period_start: date | None


class ConceptFactSortKey(BaseModel):
    """A concept's facts are sorted by CIK and unit, then newest period first.

    Within a period end, `period_start` descending puts instant facts (no start) last.
    """

    cik: int
    unit: str
    period_end: date
    period_start: date | None


class FactDetails(BaseModel):
    """A fact, with every curated column but its key.

    `value` serialises as a JSON string, at full precision.
    """

    cik: PaddedCik
    taxonomy: str
    concept: str
    unit: str
    period_start: date | None
    period_end: date
    value: Decimal
    accession_number: str | None
    filed: date | None
    form: str | None
    fiscal_year: int | None
    fiscal_period: str | None
    frame: str | None

    def company_sort_key(self) -> CompanyFactSortKey:
        return CompanyFactSortKey(
            taxonomy=self.taxonomy,
            concept=self.concept,
            unit=self.unit,
            period_end=self.period_end,
            period_start=self.period_start,
        )

    def concept_sort_key(self) -> ConceptFactSortKey:
        return ConceptFactSortKey(
            cik=self.cik,
            unit=self.unit,
            period_end=self.period_end,
            period_start=self.period_start,
        )
