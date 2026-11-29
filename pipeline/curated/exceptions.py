from pipeline.cik import padded_cik
from pipeline.curated.constants import COMPANY_NOT_FOUND_DETAIL, CONCEPT_NOT_FOUND_DETAIL
from pipeline.exceptions import NotFoundError


class CompanyNotFoundError(NotFoundError):
    """No curated company has this CIK."""

    def __init__(self, cik: int) -> None:
        super().__init__(COMPANY_NOT_FOUND_DETAIL.format(cik=padded_cik(cik)))
        self.cik = cik


class ConceptNotFoundError(NotFoundError):
    """No curated concept has this taxonomy and name."""

    def __init__(self, taxonomy: str, concept: str) -> None:
        super().__init__(CONCEPT_NOT_FOUND_DETAIL.format(taxonomy=taxonomy, concept=concept))
        self.taxonomy = taxonomy
        self.concept = concept
