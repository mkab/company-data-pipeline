from datetime import date

# A listed company fact, as (concept, unit, period_start, period_end)
type CompanyFactRow = tuple[str, str, date | None, date]
# A listed concept fact, as (cik, unit, period_start, period_end)
type ConceptFactRow = tuple[int, str, date | None, date]
