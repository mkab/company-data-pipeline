SERVER_NAME = "company-data-pipeline"

SERVER_INSTRUCTIONS = (
    "Public data about SEC registrants, from SEC EDGAR: companies by CIK and ticker, "
    "the filings and XBRL facts of the tracked companies, and the concepts the facts are tagged "
    "with. Find a company's CIK with list_companies first. A list returns one page: pass its "
    "`next_cursor` back as `cursor` for the next one, and stop when it is null."
)

# The API answers from one database query per call
API_TIMEOUT_SECONDS = 30.0

TAXONOMY_DESCRIPTION = "The concept's taxonomy, such as `us-gaap`, `ifrs-full` or `dei`"
CONCEPT_DESCRIPTION = "The concept's name within its taxonomy, such as `Revenues`"
