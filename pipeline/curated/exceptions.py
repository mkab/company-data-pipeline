from pipeline.cik import padded_cik
from pipeline.curated.constants import COMPANY_NOT_FOUND_DETAIL
from pipeline.exceptions import NotFoundError


class CompanyNotFoundError(NotFoundError):
    """No curated company has this CIK."""

    def __init__(self, cik: int) -> None:
        super().__init__(COMPANY_NOT_FOUND_DETAIL.format(cik=padded_cik(cik)))
        self.cik = cik
