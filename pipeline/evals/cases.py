import tomllib
from decimal import Decimal
from typing import TYPE_CHECKING

from pipeline.evals.types import EvalCasesFile

if TYPE_CHECKING:
    from pathlib import Path

    from pipeline.evals.types import EvalCase


def load_eval_cases(path: Path) -> list[EvalCase]:
    """Return the eval cases listed in the TOML file at `path`, in file order.

    Raises `pydantic.ValidationError` on a malformed case or an id listed twice.
    """
    with path.open("rb") as file:
        # Never through `float`, which would round an expected number
        content = tomllib.load(file, parse_float=Decimal)
    return EvalCasesFile.model_validate(content).cases
